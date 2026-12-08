"""Tests for davnai.py's own logic (run: python -m pytest tests). Rendering tests need ffmpeg."""
import base64
import http.server
import argparse
import json
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "davnai-video" / "scripts"))
import davnai  # noqa: E402

FFMPEG = shutil.which("ffmpeg") is not None


def fake_words(n=24, pause_at=12):
    words, t = [], 0.2
    for i in range(n):
        if i == pause_at:
            t += 2.0
        words.append([f"w{i}" + ("." if i % 6 == 5 else ""), round(t, 2), round(t + 0.3, 2)])
        t += 0.4
    return words


def test_lines_split_at_sentences_and_pauses():
    lines = davnai.split_lines(fake_words())
    assert [ln["id"] for ln in lines] == [1, 2, 3, 4]
    assert lines[0]["words"][-1][0] == "w5."


def test_keep_uses_line_numbers_not_times():
    lines = davnai.split_lines(fake_words())
    spans = davnai.keep_spans(lines, [[3, 4], {"from": [1, 2], "to": [1, 3]}], 20)
    assert spans[0][0] == pytest.approx(lines[2]["start"] - 0.08)
    assert spans[1][0] == pytest.approx(lines[0]["words"][1][1] - 0.08)
    with pytest.raises(davnai.Problem):
        davnai.keep_spans(lines, [[9, 10]], 20)
    with pytest.raises(davnai.Problem):
        davnai.keep_spans(lines, [{"from": [1, 99], "to": [2, 1]}], 20)


def test_tighten_shortens_long_pauses_only():
    words = fake_words()
    spans = davnai.tighten([(0.1, 11.0)], words)
    assert len(spans) == 2
    total = sum(e - s for s, e in spans)
    assert 10.9 - total == pytest.approx(2.1 - 0.3, abs=0.01)


def test_timeline_maps_words_with_speed_and_transitions():
    words = [[w[0], w[1], w[2], 1] for w in fake_words(12, pause_at=99)]
    pieces = [{"s": 0.0, "e": 2.4, "group": 0}, {"s": 2.4, "e": 4.8, "group": 1}]
    plain = davnai.Timeline([dict(p) for p in pieces], None, 1.0)
    assert plain.duration == pytest.approx(4.8)
    fast = davnai.Timeline([dict(p) for p in pieces], None, 2.0)
    assert fast.duration == pytest.approx(2.4)
    flash = davnai.Timeline([dict(p) for p in pieces], "flash", 1.0)
    assert flash.duration == pytest.approx(4.8 - 0.2)
    mapped = flash.words(words)
    assert mapped[0][1] == pytest.approx(0.2)
    assert all(a[1] <= b[1] for a, b in zip(mapped, mapped[1:]))


def test_zoom_pieces_follow_lines():
    lines = davnai.split_lines(fake_words())
    pieces = [{"s": 0.0, "e": 12.0, "group": 0}]
    zoomed = davnai.apply_zooms(pieces, {"zoom": [{"lines": [2, 2], "amount": 1.3}]}, lines)
    assert any(p.get("z") == 1.3 for p in zoomed)
    auto = davnai.apply_zooms([{"s": 0.0, "e": 12.0, "group": 0}], {"auto_zoom": True}, lines)
    assert {p.get("z") for p in auto} == {1.0, 1.12}


def test_ass_colours_are_bgr_with_alpha():
    assert davnai.ass_colour("#FF8800") == "&H000088FF"
    assert davnai.ass_colour("#fff", 0.5) == "&H80FFFFFF"
    assert davnai.ass_time(3661.5) == "1:01:01.50"


def test_ticket_round_trip():
    raw = json.dumps({"v": "vid", "p": "pass", "s": 8, "n": 2, "b": 10, "u": "https://davnai.com"})
    ticket = base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")
    assert davnai.read_ticket(ticket)["u"] == "https://davnai.com"
    with pytest.raises(davnai.Problem):
        davnai.read_ticket("not-a-ticket")


class FakeDavnai(http.server.BaseHTTPRequestHandler):
    parts: dict = {}
    completed: list = []

    def log_message(self, *args):
        pass

    def do_PUT(self):
        assert self.headers["Authorization"] == "Bearer pass"
        n = int(self.path.rsplit("/", 1)[1])
        FakeDavnai.parts[n] = self.rfile.read(int(self.headers["Content-Length"]))
        self._reply({"etag": f"e{n}"})

    def do_POST(self):
        FakeDavnai.completed.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self._reply({"ok": True})

    def _reply(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def test_upload_sends_every_part_then_finishes(tmp_path):
    data = bytes(range(256)) * 100  # 25,600 bytes
    f = tmp_path / "final.mp4"
    f.write_bytes(data)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeDavnai)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        raw = json.dumps({"v": "vid", "p": "pass", "s": 10000, "n": 3, "b": len(data), "u": f"http://127.0.0.1:{server.server_port}"})
        ticket = base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")
        assert davnai.main(["upload", str(f), ticket]) == 0
    finally:
        server.shutdown()
    assert b"".join(FakeDavnai.parts[n] for n in (1, 2, 3)) == data
    assert FakeDavnai.completed[-1] == {"parts": [{"part_number": 1, "etag": "e1"}, {"part_number": 2, "etag": "e2"}, {"part_number": 3, "etag": "e3"}]}


def test_upload_refuses_a_file_of_another_size(tmp_path, capsys):
    f = tmp_path / "final.mp4"
    f.write_bytes(b"12345")
    raw = json.dumps({"v": "vid", "p": "pass", "s": 10, "n": 1, "b": 6, "u": "http://127.0.0.1:9"})
    assert davnai.main(["upload", str(f), base64.urlsafe_b64encode(raw.encode()).decode()]) == 1
    assert "bytes" in capsys.readouterr().err


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_render_preview_versions_and_final(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "brand")
    monkeypatch.setattr(davnai, "STYLE_FILE", tmp_path / "style.json")
    video = tmp_path / "talk.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "12", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(video)], check=True)
    folder = davnai.workdir(video)
    st = video.stat()
    (folder / "transcript.json").write_text(json.dumps({"stamp": {"size": st.st_size, "mtime": int(st.st_mtime)}, "seconds": 12, "lines": davnai.split_lines(fake_words())}))
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"source": "../talk.mp4", "outputs": [{"name": "s1", "aspect": "9:16", "keep": [[3, 4], [1, 2]], "tighten": True, "captions": True, "transition": "flash", "auto_zoom": True, "hook_text": "Hi", "progress_bar": True, "end_card": "Bye"}]}))
    assert davnai.main(["render", str(plan)]) == 1  # a Short needs its beats decided first
    assert davnai.main(["direction", str(plan), "--start"]) == 0
    beats = json.loads((folder / "s1.beats.json").read_text())
    assert beats["beats"] and all(b["graphic"] == "" for b in beats["beats"])
    assert davnai.main(["render", str(plan)]) == 1  # still undecided
    for k, b in enumerate(beats["beats"]):
        b.update(job="hook" if k == 0 else "proof", kind="type" if k % 2 == 0 else "explain", graphic="card: a checklist of the steps",
                 broll="none: the speaker is the proof", camera="punch on the first word", sound="pop as the card lands", captions="on",
                 see="A white checklist card slides up at the lower right, clear of the face, and each step ticks in as it is said, then it slides away.",
                 text=["Plan", "Film"], why="The viewer sees each step as they hear it.")
    beats["summary"] = {"story": "Three quick steps to plan, film and post a video.", "music": "none: a test video"}
    (folder / "s1.beats.json").write_text(json.dumps(beats))
    assert davnai.main(["direction", str(plan)]) == 0
    assert davnai.main(["render", str(plan)]) == 0
    assert davnai.main(["render", str(plan)]) == 0  # nothing changed: kept, not made again
    assert not (folder / "s1_v2_preview.mp4").exists()
    assert davnai.main(["render", str(plan), "--force"]) == 0
    assert (folder / "s1_v1_preview.mp4").exists() and (folder / "s1_v2_preview.mp4").exists()
    assert davnai.main(["render", str(plan), "--final"]) == 0
    info = davnai.probe(folder.parent.parent / "Finished" / "talk - s1.mp4")  # finals go into Finished (owner, 2 Dec 2026)
    assert (info["width"], info["height"]) == (1080, 1920)
    assert video.stat().st_size == st.st_size  # the original is never changed


def test_motion_windows_come_from_lines_and_merge():
    timing = {"offset": 1.0, "main": 10.0, "lines": {"1": [1.2, 2.0], "2": [2.4, 3.9], "5": [7.0, 8.0]}}
    assert davnai.item_window({"type": "title", "lines": [1, 2]}, timing, 11) == pytest.approx((1.1, 4.2))
    assert davnai.item_window({"type": "end_screen", "at": "end", "seconds": 2}, timing, 11) == pytest.approx((9.0, 11.0))
    assert davnai.item_window({"type": "title", "at": "start"}, timing, 11) == pytest.approx((0.0, 3.0))
    with pytest.raises(davnai.Problem):
        davnai.item_window({"type": "title", "lines": [3, 4]}, timing, 11)  # cut lines
    assert davnai.merge_windows([(0, 2, 0), (1.5, 3, 1), (5, 6, 2)]) == [(0, 3, [0, 1]), (5, 6, [2])]


def test_motion_graphics_are_brand_coloured_seekable_html(tmp_path):
    look = davnai.brand_look({"colours": [{"hex": "#123456"}], "captions": {"font_family": "Inter"}})
    assert look["primary"] == "#123456"
    for item in [{"type": "title", "text": "Hi there", "style": s} for s in ("pop", "slide", "bounce", "words", "typewriter", "glow")] + [
        {"type": "lower_third", "name": "A", "role": "B"}, {"type": "callout", "text": "Free"}, {"type": "emoji", "emoji": "🔥"},
        {"type": "counter", "from": 0, "to": 9}, {"type": "list", "items": ["a", "b"]}, {"type": "chart", "bars": [{"label": "x", "value": 3}]},
        {"type": "quote", "text": "q"}, {"type": "chapter", "number": 1, "text": "c"}, {"type": "end_screen"},
    ]:
        html, js = davnai.motion_item(0, item, 1.0, 2.0, 540, 960, look, tmp_path, tmp_path)
        assert 'data-start="1.000"' in html and "tl." in js, item
    assert "<script>" not in davnai.motion_item(0, {"type": "title", "text": "<script>x</script>"}, 0, 1, 540, 960, look, tmp_path, tmp_path)[0]
    with pytest.raises(davnai.Problem):
        davnai.motion_item(0, {"type": "nope"}, 0, 1, 540, 960, look, tmp_path, tmp_path)


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_storyboard_lists_scenes_and_writes_a_picture_page(tmp_path, capsys):
    video = tmp_path / "talk.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "12", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(video)], check=True)
    folder = davnai.workdir(video)
    st = video.stat()
    (folder / "transcript.json").write_text(json.dumps({"stamp": {"size": st.st_size, "mtime": int(st.st_mtime)}, "seconds": 12, "lines": davnai.split_lines(fake_words())}))
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"source": "../talk.mp4", "outputs": [{"name": "s1", "keep": [[3, 4], [1, 1]], "hook_text": "Hook", "motion": [{"type": "lower_third", "name": "Ada", "lines": [3, 3]}]}]}))
    assert davnai.main(["storyboard", str(plan), "--no-wait"]) == 0
    out = capsys.readouterr().out
    assert "1. lines 3-4" in out and "lower_third: Ada" in out and "Opens with: \"Hook\"" in out
    page = (folder / "plan_storyboard.html").read_text()
    assert page.count('class="card"') == 2 and "data:image/jpeg;base64," in page


def test_every_theme_is_complete():
    assert len(davnai.THEMES) == 12
    for name, theme in davnai.THEMES.items():
        assert theme["caption_font"] in davnai.FONT_SOURCES and theme["title_font"] in davnai.FONT_SOURCES, name
        assert theme["title_style"] in ("pop", "slide", "bounce", "words", "typewriter", "glow"), name
        assert set(theme["sounds"].values()) <= set(davnai.SOUND_RECIPES), name
        for key in ("look", "transition"):
            value = theme["defaults"].get(key)
            assert value is None or value in (davnai.LOOKS if key == "look" else davnai.TRANSITIONS), (name, value)
        if name in davnai.THEME_CSS:
            davnai.THEME_CSS[name].format(s=1, t=1, h=1, g=1, a="#fff", p="#000")


def test_themes_apply_under_the_plan_and_take_the_brand_colours(monkeypatch, tmp_path):
    monkeypatch.setattr(davnai, "ensure_fonts", lambda names: {n: tmp_path / n for n in names})
    for n in davnai.FONT_SOURCES:
        (tmp_path / n).write_bytes(b"x")
    brand = {"colours": [{"hex": "#123456"}], "captions": {"look": {"accent": "#ABCDEF"}}}
    cfg, kit = davnai.themed({"transition": "cut"}, brand, davnai.theme_of({"theme": "bold"}, {}))
    assert cfg["transition"] == "cut" and cfg["look"] == "punchy" and cfg["auto_zoom"] is True  # the plan wins; the rest comes from the theme
    assert kit["captions"]["look"]["accent"] == "#ABCDEF" and kit["captions"]["font_family"] == "Anton"
    assert davnai.brand_look(kit)["primary"] == "#123456" and davnai.brand_look(kit)["theme"] == "bold"
    _, own = davnai.themed({"theme_colours": True}, brand, davnai.theme_of({}, {"theme": "neon"}))
    assert own["captions"]["look"]["accent"] == "#22D3EE" and [c["hex"] for c in own["colours"]] == davnai.THEMES["neon"]["colours"]
    _, bare = davnai.themed({}, {}, davnai.theme_of({"theme": "luxury"}, {}))  # no Brand Kit: the theme's own colours, not Davnai's
    assert davnai.brand_look(bare)["primary"] == davnai.THEMES["luxury"]["colours"][0]
    assert davnai.brand_look({})["primary"] == "#1F2937"
    custom = davnai.theme_of({"theme": {"base": "clean", "caption": {"words": 2}, "title_font": "BebasNeue-Regular.ttf"}}, {})
    assert custom["caption"]["words"] == 2 and custom["title_font"] == "BebasNeue-Regular.ttf" and custom["caption"]["size"] == davnai.THEMES["clean"]["caption"]["size"]
    with pytest.raises(davnai.Problem):
        davnai.theme_of({"theme": "nope"}, {})
    with pytest.raises(davnai.Problem):
        davnai.theme_of({"theme": {"base": "clean", "title_font": "Comic.ttf"}}, {})


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_built_in_sounds_are_made_on_the_computer(monkeypatch, tmp_path):
    monkeypatch.setattr(davnai, "SOUNDS_DIR", tmp_path)
    for name in davnai.SOUND_RECIPES:
        info = davnai.probe(davnai.sound_file(name))
        assert info["audio"] and 0.05 < info["seconds"] < 2, name
    assert davnai.sound_file("nope") is None


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_quality_checks_find_black_and_quiet_video(tmp_path):
    bad = tmp_path / "bad.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=320x240:d=3", "-f", "lavfi", "-i", "sine=frequency=300:d=3", "-filter:a", "volume=0.05", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(bad)], check=True)
    notes = davnai.quality_checks(bad, {}, {})
    assert any(n.startswith("⚠ black picture") for n in notes) and any("⚠ loudness" in n for n in notes)


def test_effect_windows_and_filters():
    words = [["a", 1.0, 1.4, 1], ["b", 1.5, 2.0, 1], ["c", 3.0, 3.5, 2]]
    assert davnai.fx_window({"type": "shake", "lines": [1, 1]}, words, 10) == pytest.approx((0.95, 2.05))
    assert davnai.fx_window({"type": "flash", "lines": 2}, words, 10) == pytest.approx((2.95, 3.2))
    assert davnai.fx_window({"type": "grain", "all": True}, words, 10) == (0.0, 10)
    with pytest.raises(davnai.Problem):
        davnai.fx_window({"type": "shake", "lines": [5, 6]}, words, 10)
    for kind in ("shake", "flash", "rgb", "glitch", "blur", "bw", "vhs", "grain"):
        assert davnai.fx_chain(kind, 540, 960, {})
    with pytest.raises(davnai.Problem):
        davnai.fx_chain("nope", 540, 960, {})
    graph, label = davnai.fx_graph("v", {"fx": [{"type": "rgb", "lines": [1, 1]}, {"type": "behind", "text": "x", "lines": [2, 2]}]}, words, 10, 540, 960, 30)
    assert label == "fx0" and any("enable='between(t,0.950,2.050)'" in g for g in graph)


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_beats_are_found_in_music(tmp_path):
    music = tmp_path / "beat.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "aevalsrc='0.6*sin(2*PI*60*t)*exp(-mod(t,0.5)*12)':d=6", str(music)], check=True)
    beats = davnai.beats_of(music)
    assert 9 <= len(beats) <= 13
    assert all(0.4 <= b - a <= 0.6 for a, b in zip(beats, beats[1:]))
    graph, label = davnai.beat_pulse("v", beats, 540, 960, 30)
    assert label == "bp" and "zoompan" in graph[0]


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_words_behind_put_the_person_back_on_top(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "brand")
    out = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=blue:s=180x320:d=3:r=30", "-f", "lavfi", "-i", "sine=d=3", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(out)], check=True)

    def fake_cutout(seg, person):  # a red "person" in the middle; see-through elsewhere
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(seg), "-vf", "format=rgba,geq=r=255:g=0:b=0:a='if(between(X,W*0.4,W*0.6),255,0)'", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", str(person)], check=True)

    monkeypatch.setattr(davnai, "cut_out_person", fake_cutout)
    davnai.apply_behind(out, [(0.5, 2.5, {"text": "MONEY"})], {}, 180, 320, True, tmp_path, "v", 0.0)
    frame = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "1.5", "-i", str(out), "-frames:v", "1", "-vf", "crop=4:4:88:150", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    assert frame[0] > 200 and frame[2] < 60  # the person (red) is in front of the words
    assert davnai.probe(out)["audio"]


def test_style_sits_under_the_plan(monkeypatch, tmp_path):
    monkeypatch.setattr(davnai, "STYLE_FILE", tmp_path / "style.json")
    assert davnai.main(["style", "--set", "caption_words=3", "look=warm", "--note", "likes warm"]) == 0
    assert davnai.with_style({"look": "cool"}) == {"caption_words": 3, "look": "cool"}
    assert davnai.load_style()["notes"][-1].endswith("likes warm")
    assert davnai.main(["style", "--unset", "look"]) == 0
    assert davnai.load_style()["preferences"] == {"caption_words": 3}


def test_unchanged_outputs_have_the_same_fingerprint(tmp_path):
    a = davnai.output_digest({"name": "s", "keep": [[1, 2]]}, {}, tmp_path, False)
    assert a == davnai.output_digest({"keep": [[1, 2]], "name": "s"}, {}, tmp_path, False)
    assert a != davnai.output_digest({"name": "s", "keep": [[1, 3]]}, {}, tmp_path, False)
    assert a != davnai.output_digest({"name": "s", "keep": [[1, 2]]}, {}, tmp_path, True)


def test_review_notes_come_back_as_lines():
    text = "\n".join(davnai.notes_text({"name": "s", "version": 2, "marks": [{"kind": "cut", "time": 65.2, "line": 14, "said": "so um", "note": ""}, {"kind": "change", "time": None, "note": "warmer"}]}))
    assert "[cut] 1:05 line 14 (\"so um\"): (no note)" in text and "[change] whole video: warmer" in text


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_many_cuts_never_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "brand")
    monkeypatch.setattr(davnai, "STYLE_FILE", tmp_path / "style.json")
    video = tmp_path / "long.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=29.97", "-f", "lavfi", "-i", "sine=sample_rate=44100", "-t", "40", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(video)], check=True)
    words, t = [], 0.3
    while t < 39:
        words.append([f"w{len(words)}" + ("." if len(words) % 7 == 6 else ""), round(t, 3), round(t + 0.27, 3)])
        t += 0.33 + (0.85 if len(words) % 5 == 0 else 0)
    folder = davnai.workdir(video)
    st = video.stat()
    lines = davnai.split_lines(words)
    (folder / "transcript.json").write_text(json.dumps({"stamp": {"size": st.st_size, "mtime": int(st.st_mtime)}, "seconds": 40, "lines": lines}))
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"source": "../long.mp4", "outputs": [{"name": "d", "aspect": "source", "keep": [[i, i + 1] for i in range(1, len(lines) - 2, 3)], "tighten": True, "speed": 1.1, "checks": False}]}))
    assert davnai.main(["render", str(plan)]) == 0
    timing = json.loads((folder / "d_v1.timing.json").read_text())
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", str(folder / "d_v1_preview.mp4")], capture_output=True, text=True).stdout
    assert abs(float(out) - timing["main"]) < 0.02


def test_an_empty_brand_kit_is_named_and_offered(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "brand")
    pack = {"version": 1, "name": None, "handle": None, "voice": None, "colours": [], "captions": {"style": "highlight", "style_name": "Highlight", "look": {}}, "logo": None, "intro": {"choice": "animated", "file": None, "note": "x"}, "outro": {"choice": "animated", "file": None, "note": "x"}}
    monkeypatch.setattr(davnai, "http", lambda url, **k: (200, {}, json.dumps(pack).encode()))
    assert davnai.main(["brand", "https://davnai.com/api/brand/pack?k=x"]) == 0
    out = capsys.readouterr().out
    assert "no colours, logo, handle, voice yet" in out and "update_brand_kit" in out
    assert json.loads((tmp_path / "brand" / "brand.json").read_text())["colours"] == []


LOOK = {"size": 0.075}
MARGINS = {"tall": {"top": 0.12, "bottom": 0.34}, "wide": {"top": 0.08, "bottom": 0.1}}


def test_captions_and_titles_move_off_the_face():
    low_face = (200, 650, 130, 130)  # near the bottom of a 540x960 frame
    assert davnai.clear_place(None, 540, 960, LOOK, MARGINS, "bottom") == "bottom"
    assert davnai.clear_place(low_face, 540, 960, LOOK, {"tall": {"top": 0.12, "bottom": 0.2}, "wide": MARGINS["wide"]}, "bottom") == "top"
    high_face = (200, 120, 130, 130)
    assert davnai.keep_off_face({"type": "title", "text": "Hi"}, high_face, 540, 960).get("position") not in (None, "top")
    assert davnai.keep_off_face({"type": "title", "position": "top"}, high_face, 540, 960)["position"] == "top"  # the plan's choice wins
    assert "position" not in davnai.keep_off_face({"type": "title"}, None, 540, 960)


def test_face_lands_where_the_crop_puts_it():
    box = (1200, 300, 200, 200)  # in a 1920x1080 source
    x, y, fw, fh = davnai.face_to_output(box, 1920, 1080, 540, 960, 1.0, "crop")
    cw = 1080 * 540 / 960
    assert x == pytest.approx((1200 - (1920 - cw)) * 960 / 1080)
    assert fw == pytest.approx(200 * 960 / 1080)
    focus = davnai.auto_focus({}, [box], 1920, 1080, 540, 960)
    centre = davnai.face_to_output(box, 1920, 1080, 540, 960, focus, "crop")
    assert centre[0] + centre[2] / 2 == pytest.approx(270, abs=1)  # the speaker ends up in the middle
    assert davnai.auto_focus({"focus_x": 0.2}, [box], 1920, 1080, 540, 960) is None
    assert davnai.auto_focus({}, [], 1920, 1080, 540, 960) is None


def test_relight_lights_build_and_golden_hour_needs_no_cut_out():
    for light in davnai.LIGHTS[:-1]:
        graph, label = davnai.relight_layers(0, {"light": light}, "v", "p", 1.0, 2.0, 540, 960, (200, 200, 130, 130), "#FFFFFF")
        assert label.startswith("r0") and any("between(t,1.000,2.000)" in g for g in graph)
    with pytest.raises(davnai.Problem):
        davnai.relight_layers(0, {"light": "disco"}, "v", "p", 1, 2, 540, 960, None, "#FFFFFF")
    assert "colorbalance" in davnai.fx_chain("relight", 540, 960, {"light": "golden_hour"})


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_spotlight_darkens_the_background_not_the_person(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "brand")
    out = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=180x320:d=3:r=30", "-f", "lavfi", "-i", "sine=d=3", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(out)], check=True)

    def fake_cutout(seg, person):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(seg), "-vf", "format=rgba,geq=r=200:g=200:b=200:a='if(between(X,W*0.4,W*0.6),255,0)'", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", str(person)], check=True)

    monkeypatch.setattr(davnai, "cut_out_person", fake_cutout)
    davnai.apply_behind(out, [(0.5, 2.5, {"type": "relight", "light": "low_key"})], {}, 180, 320, True, tmp_path, "v", 0.0)

    def pixel(x):
        return subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "1.5", "-i", str(out), "-frames:v", "1", "-vf", f"crop=2:2:{x}:150", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout[0]
    assert pixel(88) > 150 and pixel(10) < 70  # the person stays lit, the room goes dark


def test_sliced_words_land_on_the_beats():
    assert davnai.slice_times(1.0, 3.0, 3, [1.5, 2.0, 2.5, 2.9]) == [1.0, 1.5, 2.0]
    assert davnai.slice_times(1.0, 3.0, 3, [1.05, 1.5, 2.0]) == [1.05, 1.5, 2.0]
    even = davnai.slice_times(0.0, 3.0, 3, [])
    assert even == pytest.approx([0.0, 0.6, 1.2])


def test_sliced_and_poster_titles_are_written(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "brand")
    ass = tmp_path / "b.ass"
    davnai.behind_ass(ass, 540, 960, [(0.0, 2.0, {"type": "behind", "text": "stop doing this", "slice": True, "_beats": [0.5, 1.0]}),
                                     (3.0, 5.0, {"type": "poster", "text": "level up", "sub": "Episode 4"}),
                                     (6.0, 7.0, {"type": "relight", "light": "neon"})], {}, 0.0)
    events = [ln for ln in ass.read_text().splitlines() if ln.startswith("Dialogue")]
    assert [e.split("}")[-1] for e in events] == ["STOP", "DOING", "THIS", "LEVEL\\NUP", "EPISODE 4"]
    assert "\\move(" in events[0] and "0:00:00.50" in events[1]


def test_poster_and_compare_build():
    assert davnai.needs_cutout({"type": "poster"}) and not davnai.needs_cutout({"type": "compare"})
    assert not davnai.needs_cutout({"type": "relight", "light": "golden_hour"})
    graph, label = davnai.compare_graph("v", "raw", [(1.0, 2.0, {}), (4.0, 5.0, {})], 540, 960)
    assert label == "cp1" and graph[0].startswith("[raw]split=2")
    labels = davnai.compare_labels(1.0, 2.0, {"labels": ["Before", "After"]}, 540, 960)
    assert [x[2] for x in labels] == ["Before", "After"] and labels[0][3] < labels[1][3]


def test_feed_and_flythrough_graphics():
    look = davnai.brand_look({})
    html, js = davnai.motion_item(0, {"type": "feed", "caption": "hi", "_base": ("../base.mp4", 4.0)}, 0.5, 4.0, 540, 960, look, Path("."), Path("."))
    assert 'data-media-start="4.500"' in html and "feed-col" in js
    html, js = davnai.motion_item(1, {"type": "flythrough", "chapters": [{"text": "A", "line": 1}, {"text": "B", "line": 2}], "_stills": ["a.jpg", "b.jpg"]}, 0.0, 2.6, 540, 960, look, Path("."), Path("."))
    assert html.count("fly-card") == 2 and "nth-child(2)" in js
    with pytest.raises(davnai.Problem):
        davnai.chapter_stills(Path("x.mp4"), {"chapters": [{"text": "A", "line": 9}]}, {"lines": {"1": [0, 1]}}, Path("."), 0)


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_poster_freezes_and_compare_shows_both_halves(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "brand")
    out = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:d=3:r=30", "-f", "lavfi", "-i", "sine=d=3", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(out)], check=True)

    def fake_cutout(seg, person):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(seg), "-vf", "format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(between(X,W*0.4,W*0.6),255,0)'", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", str(person)], check=True)

    monkeypatch.setattr(davnai, "cut_out_person", fake_cutout)
    davnai.apply_behind(out, [(0.5, 2.5, {"type": "poster", "text": "WOW"})], {}, 180, 320, True, tmp_path, "v", 0.0)

    def crop(t, x):
        return subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(out), "-frames:v", "1", "-vf", f"crop=4:4:{x}:200", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    assert abs(crop(1.0, 88)[0] - crop(2.0, 88)[0]) < 12  # the person is frozen
    assert max(crop(1.5, 20)[:3]) < 90  # the background is the flat (dark) brand colour


def test_poster_title_fits_above_the_face():
    size, single = davnai.poster_size(["LEVEL", "UP"], 540, 960, 48, (200, 300, 140, 140))
    lines = 1 if single else 2
    assert 48 + size * lines <= 300 + 140 * 0.25 + 1
    assert davnai.poster_size(["GO"], 540, 960, 48)[1]


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_custom_effects_are_checked():
    assert davnai.fx_chain("custom", 180, 320, {"filter": "hue=h=90*t,eq=contrast=1.3"}).endswith("scale=180:320")
    for bad in ("", "[0:v]hue=h=9[x]", "movie=secret.mp4", "notafilter=1"):
        with pytest.raises(davnai.Problem):
            davnai.check_custom_filter(bad, 180, 320)


def test_picture_cycles_change_on_the_beat():
    assert davnai.cycle_times(1.0, 3.0, [1.5, 2.0, 2.5]) == [1.0, 1.5, 2.0, 2.5]
    assert davnai.cycle_times(0.0, 1.0, [], 0.4) == pytest.approx([0.0, 0.4, 0.8])
    assert davnai.needs_cutout({"type": "cycle"}) and not davnai.needs_cutout({"type": "cycle", "behind": False})
    with pytest.raises(davnai.Problem):
        davnai.cycle_images({"images": ["one.jpg"]}, Path)


def test_graphics_avoid_the_face_and_the_captions():
    face, captions = (202, 228, 136, 136), (528, 634)
    moved = davnai.keep_off_face({"type": "carousel"}, face, 540, 960, captions)
    top = davnai.SPOT_TOPS[moved["position"]][0] * 960
    assert top > 634 or top + 0.25 * 960 < 528
    html, js = davnai.motion_item(0, {"type": "glass", "title": "Hi", "items": ["a", "b"]}, 0.0, 2.0, 540, 960, davnai.brand_look({}), Path("."), Path("."))
    assert html.count("gl-row") == 2 and "gl-sheen" in js


def test_carousel_copies_its_pictures(tmp_path):
    for i in range(3):
        (tmp_path / f"{i}.jpg").write_bytes(b"x")
    project = tmp_path / "p"
    project.mkdir()
    html, _ = davnai.motion_item(2, {"type": "carousel", "images": ["0.jpg", "1.jpg", "2.jpg"]}, 0.0, 3.0, 540, 960, davnai.brand_look({}), tmp_path, project)
    assert html.count("car-card") == 3 and (project / "m2_0.jpg").exists()


def test_studio_effects_are_listed_and_branded():
    effects = davnai.studio_effects()
    assert len(effects) >= 54 and "orbit" in effects and "settings-toggles" in effects and {"news-article", "essay-page", "phone-player"} <= set(effects)
    text = davnai.ENGINE.read_text(encoding="utf-8").lower()
    assert "vibha" not in text and "claude" not in text.replace("claude-video-effects", "")


def test_studio_plan_uses_lines_not_times(tmp_path):
    for i in range(2):
        (tmp_path / f"{i}.png").write_bytes(b"x")
    resolve = lambda p: (tmp_path / p)  # noqa: E731
    items = [(2.0, 4.0, {"type": "studio", "effect": "orbit", "images": ["0.png", "1.png"], "lines": [3, 4]}),
             (5.0, 7.0, {"type": "studio", "effect": "cover-star", "text": "UP", "lines_text": ["a", "b"], "lines": [5, 5]}),
             (5.5, 7.0, {"type": "studio", "effect": "tap", "at_seconds": 1.0, "lines": [5, 5]}),
             (6.0, 7.0, {"type": "studio", "effect": "todo", "ticks_seconds": [0.5, 1], "lines": [6, 6]})]
    plan = davnai.studio_plan(items, 1.5, 0.0, resolve, tmp_path)
    assert plan[0]["fx"] == "orbit" and plan[0]["start"] == 0.5 and plan[0]["end"] == 2.5 and len(list(Path(plan[0]["images"]).iterdir())) == 2
    assert plan[1]["lines"] == "a|b" and "lines_text" not in plan[1]
    assert plan[2]["at"] == 5.0 and plan[3]["ticks"] == "5.00|5.50"
    with pytest.raises(davnai.Problem):
        davnai.studio_plan([(0, 1, {"type": "studio", "effect": "nope"})], 0, 0, resolve, tmp_path)


def test_studio_needs_its_parts(monkeypatch, tmp_path):
    monkeypatch.setattr(davnai, "MODELS_DIR", tmp_path / "none")
    assert davnai.studio_problem()
    monkeypatch.setattr(davnai, "ENGINE", tmp_path / "missing.py")
    assert "setup" in davnai.studio_problem() and davnai.studio_effects() == {}


@pytest.mark.skipif(not FFMPEG or davnai.studio_problem() is not None, reason="needs ffmpeg and the studio parts")
def test_studio_effect_renders(tmp_path):
    clip = tmp_path / "c.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:d=2:r=30", "-c:v", "libx264", str(clip)], check=True)
    plan = tmp_path / "p.json"
    plan.write_text(json.dumps({"effects": [{"fx": "backdrop-word", "start": 0.0, "end": 0.5, "text": "HI"},
                                            {"fx": "article", "start": 0.5, "end": 1.0, "text": "How one clip became seven edits", "hl": "seven"},
                                            {"fx": "essay-page", "start": 1.0, "end": 1.5, "text": "On editing", "hl": "editing"},
                                            {"fx": "phone", "start": 1.5, "end": 2.0, "name": "clip.mp4"}]}))
    out = tmp_path / "o.mp4"
    env = {**__import__("os").environ, "DAVNAI_MODELS": str(davnai.MODELS_DIR), "DAVNAI_FONTS": str(davnai.FONTS_DIR)}
    proc = subprocess.run([sys.executable, str(davnai.ENGINE), "--plan", str(plan), str(clip), str(out), "--width", "180"], env=env, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert davnai.probe(out)["width"] == 180


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_speech_audio_is_read_by_ffmpeg(tmp_path):
    pytest.importorskip("numpy")
    clip = tmp_path / "s.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1.5", "-f", "lavfi", "-i", "color=s=64x64:d=1.5", "-shortest", str(clip)], check=True)
    audio = davnai.speech_audio(clip)
    assert str(audio.dtype) == "float32" and abs(len(audio) / 16000 - 1.5) < 0.1


def test_new_windows_installs_are_found(tmp_path, monkeypatch):
    links = tmp_path / "Microsoft" / "WinGet" / "Links"
    links.mkdir(parents=True)
    monkeypatch.setattr(davnai.sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("PATH", "C:/x")
    davnai.find_new_installs()
    assert str(links) in __import__("os").environ["PATH"]


def test_split_words_are_joined_back():
    words = [["$7", 0, 1], [",000", 1, 2], ["at", 2, 3], ["8", 3, 4], ["%", 4, 5], ["non", 5, 6], ["-registered", 6, 7], ["it", 7, 8], ["'s", 8, 9], ["-", 9, 10], ["ok", 10, 11]]
    assert [w[0] for w in davnai.join_pieces(words)] == ["$7,000", "at", "8%", "non-registered", "it's", "-", "ok"]
    assert davnai.join_pieces(words)[0][1:] == [0, 2]


def test_zoom_splits_never_leave_slivers():
    pieces = davnai.split_pieces([{"s": 0.0, "e": 3.0}], [0.1, 1.0, 1.1, 2.95])
    assert [(p["s"], p["e"]) for p in pieces] == [(0.0, 1.0), (1.0, 3.0)]
    assert min(p["e"] - p["s"] for p in pieces) >= 0.25


def test_cuts_fade_and_the_sound_is_limited():
    assert davnai.CUT_FADE < 0.03 and "alimiter" in davnai.LIMITER and "acompressor" in davnai.VOICE_CLEAN


def test_scenes_move_the_video_and_fit_their_words():
    look = davnai.brand_look({})
    html, js = davnai.motion_item(0, {"type": "scene", "layout": "window", "background": "grid", "kicker": "The setup", "title": "Tax-sheltered compounding", "highlight": ["compounding"], "items": ["a", "b"]}, 1.0, 4.0, 540, 960, look, Path("."), Path("."))
    assert 'class="sc-bg' in html and html.count("sc-row") == 2 and 'video.base' in js and "scale:0.44" in js
    assert davnai.fit_title("Tax-sheltered compounding", 465, 60, 59) < davnai.fit_title("Tax-sheltered compounding", 465, 200, 59)
    paper, _ = davnai.motion_item(1, {"type": "scene", "background": "light", "title": "$0 tax", "highlight": ["$0"]}, 0, 3, 540, 960, look, Path("."), Path("."))
    assert "background:" + look["accent"] in paper  # a highlighter behind the word on paper, not yellow text
    assert davnai.readable_accent("#FFE14D", True) == "#1F1F1F" and davnai.readable_accent("#1E40AF", True) == "#1E40AF"
    with pytest.raises(davnai.Problem):
        davnai.motion_item(2, {"type": "scene", "layout": "diamond"}, 0, 3, 540, 960, look, Path("."), Path("."))


def test_words_inside_a_line_can_time_things():
    words = [["a", 1.0, 1.2, 4], ["b", 1.3, 1.5, 4], ["c", 1.6, 1.9, 4], ["d", 2.5, 2.8, 5]]
    assert davnai.word_span(words, [4, 2], [5, 1]) == (1.3, 2.8)
    assert davnai.word_span(words, [4, 3]) == (1.6, 1.9)
    assert davnai.word_span(words, [9, 1]) is None
    assert davnai.fx_window({"type": "bw", "from": [4, 2], "to": [4, 3]}, words, 10) == pytest.approx((1.25, 1.95))


def test_captions_shift_for_an_intro_and_step_aside_for_scenes(tmp_path):
    text = "Dialogue: 0,0:00:01.50,0:00:02.00,Davnai,,0,0,0,,hi"
    assert "0:00:03.50,0:00:04.00" in davnai.shift_ass(text, 2.0)
    words = [["hello", 0.5, 0.8, 1], ["there", 0.9, 1.2, 1], ["after", 5.0, 5.3, 2]]
    ass = tmp_path / "c.ass"
    davnai.write_ass(ass, 540, 960, {"captions": True, "caption_words": 2}, {}, words, 6, hide=[(0.0, 2.0)])
    events = [ln for ln in ass.read_text().splitlines() if ln.startswith("Dialogue")]
    low = [e for e in events if "hello" in e.lower()]
    assert low and all(",0,0,53,," in e and "\\an2" in e for e in low)  # still shown, at the bottom of the frame
    assert any("after" in e.lower() and ",0,0,0,," in e for e in events)


def test_pace_and_picture_sounds():
    nums = davnai.pace_numbers([2.0, 4.0, 9.0], 10.0, [["a", 0.5, 0.7, 1], ["b", 0.8, 1.0, 1]])
    assert nums["visual_changes"] == 3 and nums["longest_still_seconds"] == 5.0 and nums["first_word_seconds"] == 0.5
    words = [["a", 1.0, 1.2, 1], ["b", 1.25, 1.4, 1], ["c", 3.0, 3.3, 2]]
    sounds = davnai.picture_sounds({"zoom": [{"lines": [1, 1]}, {"lines": [2, 2], "style": "smooth"}], "fx": [{"type": "behind", "text": "X", "lines": [1, 1]}, {"type": "glitch", "lines": [2, 2]}]}, words, 5, [])
    assert [n for _, n in sounds] == ["impact", "whoosh"]  # the zoom's swoosh would land on the hit: thinned
    assert "sidechaincompress" in davnai.DUCK and "dynaudnorm" in davnai.VOICE_CLEAN


def test_back_to_back_scenes_hold_the_video_still():
    look = davnai.brand_look({})
    _html, js_in = davnai.motion_item(0, {"type": "scene", "layout": "window", "title": "#9 Ram", "_hold_in": True, "_hold_out": True}, 1.0, 1.6, 540, 960, look, Path("."), Path("."))
    assert "tl.set(\"video.base\"" in js_in and "scale:1,x:0,y:0" not in js_in
    _html, js = davnai.motion_item(1, {"type": "scene", "layout": "window", "title": "#10 Subaru"}, 1.0, 1.6, 540, 960, look, Path("."), Path("."))
    assert "fromTo(\"video.base\"" in js and "scale:1,x:0,y:0" in js


def test_every_theme_draws_scenes_its_own_way():
    assert set(davnai.THEMES) - {"bold"} <= set(davnai.SCENE_KITS)
    looks = {}
    for theme in davnai.THEMES:
        look = {**davnai.brand_look({}), "theme": theme}
        kit = davnai.scene_kit(look)
        assert set(kit["layouts"]) <= set(davnai.SCENE_LAYOUTS), theme
        looks[theme] = (kit["enter"], kit["deco"], kit.get("frame"), tuple(kit["layouts"][:2]))
    assert len(set(looks.values())) >= 10  # not one template in different colours


def test_old_cut_out_layouts_become_boxed_and_the_person_is_never_cut_out():
    """The speaker stays in their own room: cover/stage/sticker from older plans draw as card/split/tilt."""
    look = {**davnai.brand_look({}), "theme": "editorial"}
    for old in ("cover", "stage", "sticker"):
        html, js = davnai.motion_item(0, {"type": "scene", "layout": old, "title": "x"}, 1.0, 2.0, 540, 960, look, Path("."), Path("/tmp"))
        assert "co-person" not in html and ".webm" not in html
    assert not hasattr(davnai, "cutout_scene") and not hasattr(davnai, "CUTOUT_LAYOUTS")
    for kit in davnai.SCENE_KITS.values():
        assert not set(kit.get("layouts", [])) & {"cover", "stage", "sticker"} and len(kit.get("layouts", ["a", "b"])) >= 2


def test_round_frames_follow_the_face_and_frames_scale():
    moves, (cx, cy, r) = davnai.face_circle((200, 300, 120, 120), 540, 960, "circle")
    assert moves["transformOrigin"] == "0 0" and abs(moves["x"] + moves["scale"] * 260 - cx) <= 1 and abs(moves["y"] + moves["scale"] * 360 - cy) <= 1
    assert davnai.css_to_gsap("border:4px solid red;box-shadow:0 0 10px red", 0.5) == {"border": "8.0px solid red", "boxShadow": "0 0 20.0px red"}


def test_the_last_looks_are_remembered(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "STYLE_FILE", tmp_path / "style.json")
    for theme in ("editorial", "neon"):
        davnai.remember_look({"theme": theme, "motion": [{"type": "scene", "layout": "cover"}, {"type": "scene", "layout": "stage"}]})
    recent = davnai.load_style()["recent"]
    assert [r["theme"] for r in recent] == ["editorial", "neon"] and recent[0]["layouts"] == ["cover", "stage"]


def test_hdr_phone_video_is_made_sdr(monkeypatch):
    """Phone HDR (HLG) is tone-mapped to normal colour and every output is tagged bt709."""
    monkeypatch.setattr(davnai, "_zscale", True)
    out = davnai.shape("0:v", "o", 1080, 1920, 540, 960, 0.5, 30, "crop", True)
    assert "tonemap" in out[0] and out[-1].endswith("[o]")
    assert davnai.shape("0:v", "o", 1080, 1920, 540, 960, 0.5, 30) == davnai.shape("0:v", "o", 1080, 1920, 540, 960, 0.5, 30, "crop", False)
    assert "tonemap" not in "".join(davnai.shape("0:v", "o", 1080, 1920, 540, 960, 0.5, 30))
    assert "arib-std-b67" in davnai.HDR_TRANSFERS
    assert "bt709" in davnai.SDR_TAGS


def test_every_card_kind_draws_in_every_theme():
    """Floating cards: each kind renders in each theme's skin, with no global class names that could clash."""
    samples = {
        "stat": {"value": 7000, "prefix": "$", "chip": "+8%"}, "rank": {"number": 3, "of": 10, "name": "Audi"},
        "follow": {"name": "Tips"}, "checklist": {"items": ["a", "b"]}, "steps": {"items": ["a", "b"]},
        "chat": {"messages": [{"from": "them", "text": "hi"}, {"from": "me", "text": "yo"}]}, "comment": {"text": "wow"},
        "notification": {"title": "Paid"}, "bars": {"bars": [{"label": "A", "value": 2}, {"label": "B", "value": 1}]},
        "compare": {"left": {"label": "A", "value": "1", "good": True}, "right": {"label": "B", "value": "2", "good": False}},
        "price": {"item": "Car", "price": "$1"}, "search": {"text": "cars"}, "progress": {"label": "Goal", "value": 50},
    }
    assert set(samples) == set(davnai.CARD_KINDS)
    for theme in davnai.CARD_SKINS:
        look = {**davnai.brand_look({}), "theme": theme}
        for kind, extra in samples.items():
            html, js = davnai.motion_item(4, {"type": "card", "kind": kind, **extra}, 1.0, 3.0, 540, 960, look, Path("."), Path("/tmp"))
            assert 'class="g cd"' in html and "autoAlpha:0" in js
            assert not re.search(r'class="(row|mk|v|c|b|bar|chip|msg)"', html)
            assert not re.search(r"from\([^)]*autoAlpha:0\.\d", js)  # from() with a partial autoAlpha doesn't seek right in HyperFrames
    with pytest.raises(davnai.Problem):
        davnai.motion_item(0, {"type": "card", "kind": "nope"}, 0, 2, 540, 960, davnai.brand_look({}), Path("."), Path("/tmp"))


# ---------------------------------------------------------------- 3.0: workspace and direction


def test_studio_folders_and_projects(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "STYLE_FILE", tmp_path / "style.json")
    rec = tmp_path / "anywhere" / "talk.mp4"
    rec.parent.mkdir()
    rec.write_bytes(b"x")
    folder = davnai.workdir(rec)
    studio = davnai.STUDIO_DIR
    assert folder == studio / "Projects" / "talk.mp4.davnai"
    for sub in davnai.STUDIO_FOLDERS:
        assert (studio / sub).is_dir(), sub
    assert (studio / "README.txt").exists() and (studio / "My Style" / "Learnings.md").exists()
    assert json.loads((folder / "source.json").read_text())["source"] == str(rec.resolve())
    assert davnai.workdir(rec) == folder  # the same video keeps its project
    other = tmp_path / "elsewhere" / "talk.mp4"
    other.parent.mkdir()
    other.write_bytes(b"y")
    assert davnai.workdir(other).name == "talk.mp4 (2).davnai"  # same name, different video
    # Plans in the project still find the video and files beside it by their short names.
    (rec.parent / "car.jpg").write_bytes(b"j")
    assert davnai.in_plan(folder, "talk.mp4") == rec.resolve()
    assert davnai.in_plan(folder, "car.jpg") == (rec.parent / "car.jpg").resolve()
    # An older folder next to the video keeps being used.
    old = tmp_path / "old" / "clip.mp4"
    old.parent.mkdir()
    old.write_bytes(b"z")
    (old.parent / "clip.mp4.davnai").mkdir()
    assert davnai.workdir(old) == old.parent / "clip.mp4.davnai"


def _lines(n=6):
    return davnai.split_lines(fake_words(n * 4, pause_at=99))


def _beat(lines, job="proof", kind="explain", **kw):
    base = {"lines": lines, "job": job, "kind": kind, "graphic": "card: the steps", "broll": "none: the face carries it",
            "camera": "punch on the key word", "sound": "pop on landing", "captions": "on",
            "see": "A white card slides up at the lower right, clear of the face, and the three steps tick in one by one as they are said.",
            "text": ["Plan", "Film", "Post"], "why": "The viewer sees the steps as they hear them."}
    return {**base, **kw}


def test_direction_needs_every_decision_with_a_reason():
    lines = _lines()
    ids = [ln["id"] for ln in lines]
    good = [_beat([i, i], job="hook" if i == 1 else "proof", kind=("type", "explain")[i % 2]) for i in ids]
    errors, warnings, summary = davnai.check_direction(good, lines, ids)
    assert errors == [] and summary["beats"] == len(ids)
    bare = [_beat([1, 1], broll="none"), _beat([2, 2], sound=""), _beat([3, 3], job="intro")]
    errors, _, _ = davnai.check_direction(bare, lines, ids)
    assert any("Beat 1" in e and "broll" in e for e in errors) and any("Beat 2" in e and "sound" in e for e in errors)
    assert any("Beat 3" in e and "job" in e for e in errors)
    errors, _, _ = davnai.check_direction([_beat([1, 99])], lines, ids)
    assert errors and "isn't in the transcript" in errors[0]
    errors, _, _ = davnai.check_direction([_beat([1, 1], graphic="none: talk", broll="none: talk")], lines, ids)
    assert any("needs a graphic or B-roll" in e for e in errors)


def test_direction_warns_on_sameness_missing_lines_and_invented_numbers():
    lines = _lines()
    ids = [ln["id"] for ln in lines]
    same = [_beat([i, i], kind="talk", graphic="none: breather", broll="none: breather") for i in ids[:3]]
    _, warnings, _ = davnai.check_direction(same, lines, ids)
    text = " ".join(warnings)
    assert "all \"talk\"" in text and "Lines with no beat" in text and "a quarter" in text and "Beat 1 is plain talk" in text
    _, warnings, _ = davnai.check_direction([_beat([1, 1], graphic="stat card: 87% saved")], lines, [1])
    assert any("87" in w for w in warnings)


def test_start_beats_covers_every_kept_line_once():
    lines = _lines()
    ids = [ln["id"] for ln in lines]
    beats = davnai.start_beats(lines, ids)
    flat = [n for b in beats for n in range(b["lines"][0], b["lines"][1] + 1)]
    assert flat == ids
    assert all(set(davnai.BEAT_DECISIONS) <= set(b) for b in beats)


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_storyboard_shows_beat_decisions_and_a_notes_box(tmp_path, capsys):
    video = tmp_path / "talk.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "12", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(video)], check=True)
    folder = davnai.workdir(video)
    st = video.stat()
    (folder / "transcript.json").write_text(json.dumps({"stamp": {"size": st.st_size, "mtime": int(st.st_mtime)}, "seconds": 12, "lines": davnai.split_lines(fake_words())}))
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"source": "talk.mp4", "outputs": [{"name": "s1", "keep": [[1, 2]]}]}))
    (folder / "s1.beats.json").write_text(json.dumps({"beats": [_beat([1, 1], job="hook", kind="type", recipe="phrase-catch"), _beat([2, 2])]}))
    assert davnai.main(["storyboard", str(plan), "--no-wait"]) == 0
    out = capsys.readouterr().out
    assert "Beat 1 · 0:00" in out and "What you see: A white card" in out and "Camera: punch on the key word" in out and "Why:" in out
    assert "phrase-catch" not in out  # working names stay out of what the person reads
    page = (folder / "plan_storyboard.html").read_text()
    assert "<textarea" in page and "Copy my notes" in page and "data:image/jpeg" in page
    assert page.count('class="send"') == 3 and 'data-key="all"' in page and 'data-label="s1 beat 2"' in page


def test_storyboard_page_takes_notes_per_beat_and_one_for_everything(tmp_path, monkeypatch):
    import time
    import urllib.request
    page = tmp_path / "plan_storyboard.html"
    page.write_text(davnai.STORYBOARD_PAGE.replace("__CARDS__", davnai.note_box("s1|beat 2", "s1 beat 2", "note")))
    feedback = tmp_path / "plan_storyboard_feedback.json"
    ports = []
    orig = http.server.ThreadingHTTPServer.server_activate
    def activate(self):
        orig(self)
        ports.append(self.server_address[1])
    monkeypatch.setattr(http.server.ThreadingHTTPServer, "server_activate", activate)
    args = argparse.Namespace(port=0, wait=1, no_browser=True)
    result = {}
    t = threading.Thread(target=lambda: result.update(davnai.serve_storyboard(page, feedback, args)))
    t.start()
    while not ports:
        time.sleep(0.01)
    base = f"http://127.0.0.1:{ports[0]}"
    assert b"One note for the whole storyboard" in urllib.request.urlopen(base + "/").read()
    post = lambda path, notes: urllib.request.urlopen(urllib.request.Request(base + path, json.dumps({"notes": notes}).encode(), {"Content-Type": "application/json"}))  # noqa: E731
    post("/save", [{"key": "s1|beat 2", "label": "s1 beat 2", "note": "bigger card"}])
    assert json.loads(feedback.read_text())["notes"][0]["note"] == "bigger card"
    post("/done", [{"key": "s1|beat 2", "label": "s1 beat 2", "note": "bigger card"}, {"key": "all", "label": "Whole storyboard", "note": "warmer colours"}, {"key": "x", "label": "x", "note": "  "}])
    t.join(5)
    text = davnai.storyboard_feedback_text(result)
    assert result["done"] and text[1] == "  Whole storyboard: warmer colours" and text[2] == "  s1 beat 2: bigger card"
    assert davnai.storyboard_feedback_text({"notes": [], "done": True})[0].startswith("The person approved")


def test_effects_by_short_name_and_menu():
    assert davnai.studio_name("/effects glass") == "glass-widgets"
    assert davnai.studio_name("Article") == "news-article" and davnai.studio_name("iphone") == "phone-player"
    assert davnai.studio_name("toggles") == "settings-toggles" and davnai.studio_name("spotlight") == "spotlight"
    assert "glitter-spotlight" in davnai.studio_looks()
    menu = davnai.effects_menu("article")
    assert len(menu) == 1 and "news-article" in menu[0]
    assert any("phone-player" in row for row in davnai.effects_menu("phone"))
    assert len(davnai.effects_menu("")) >= 54 + len(davnai.SIGNATURE_FX)
    assert davnai.effects_menu("zzzz") == []
    plan = davnai.studio_plan([(1.0, 2.0, {"type": "studio", "effect": "glass", "lines": [1, 1]})], 0.0, 0.0, Path, Path("."))
    assert plan[0]["fx"] == "glass-widgets"


def test_4k_finals_and_small_previews():
    assert davnai.target_size("9:16", 1080, 1920, True, davnai.resolution_of({"resolution": "4k"})) == (2160, 3840)
    assert davnai.target_size("9:16", 1080, 1920, False, davnai.resolution_of({"resolution": "4k"})) == (540, 960)
    assert davnai.target_size("16:9", 1920, 1080, True, davnai.resolution_of({})) == (1920, 1080)
    assert davnai.target_size("source", 3840, 2160, True, 2) == (3840, 2160)
    assert davnai.target_size("source", 3840, 2160, True, 1) == (1920, 1080)
    with pytest.raises(davnai.Problem):
        davnai.resolution_of({"resolution": "8k"})


def test_desktop_sandbox_keeps_projects_next_to_the_video(tmp_path, monkeypatch, capsys):
    video = tmp_path / "Downloads" / "talk.mp4"
    video.parent.mkdir()
    video.write_bytes(b"x")
    monkeypatch.setenv("DAVNAI_SANDBOX", "1")
    assert davnai.sandboxed()
    assert davnai.workdir(video) == video.with_name("talk.mp4.davnai")
    assert not davnai.STUDIO_DIR.exists()  # no invisible Davnai Studio in the sandbox's home
    davnai.cmd_workspace(None)
    assert "next to the video" in capsys.readouterr().out
    monkeypatch.setenv("DAVNAI_SANDBOX", "0")
    assert not davnai.sandboxed()
    assert davnai.workdir(video) == video.with_name("talk.mp4.davnai")  # an existing project beside the video is kept


def test_the_one_file_script_knows_its_engine():
    assert davnai.ENGINE_SHA256 == davnai.engine_fingerprint(davnai.ENGINE_BUNDLED), "run python tools/build_library.py"


def test_engine_downloads_only_when_its_fingerprint_matches(tmp_path, monkeypatch):
    good = davnai.ENGINE_BUNDLED.read_bytes()
    home = tmp_path / "engine" / "fx.py"
    monkeypatch.setattr(davnai, "ENGINE", home)
    monkeypatch.setattr(davnai, "ENGINE_HOME", home)
    monkeypatch.delenv("DAVNAI_SITE", raising=False)
    asked = []
    def fake_http(url, *a, **k):
        asked.append(url)
        return (200, {}, b"print('not ours')") if "evil" in url or "davnai.com" in url else (200, {}, good)
    monkeypatch.setattr(davnai, "http", fake_http)
    assert not davnai.ensure_engine("https://evil.example")  # wrong file: refused, nothing written
    assert not home.exists()
    assert not davnai.ensure_engine("http://staging.davnai.test")  # not https: never asked
    assert all(u.startswith("https://") for u in asked)
    assert davnai.ensure_engine("https://staging.example")
    assert home.read_bytes() == good and davnai.engine_ready()
    assert (home.parent / "site.txt").read_text() == "https://staging.example"
    assert asked[-1] == "https://staging.example/skills/fx.py"


def test_finals_go_into_finished_and_nothing_else(tmp_path, monkeypatch):
    """Owner, 2 Dec 2026: finished videos in one folder with only the finished videos."""
    monkeypatch.setattr(davnai, "STUDIO_DIR", tmp_path / "Davnai Studio")
    monkeypatch.setattr(davnai, "sandboxed", lambda: False)
    source = tmp_path / "talk.mp4"
    source.write_bytes(b"x")
    project = tmp_path / "Davnai Studio" / "Projects" / "talk.mp4.davnai"
    project.mkdir(parents=True)
    made = project / "short-1_final.mp4"
    made.write_bytes(b"one")
    first = davnai.file_final(made, project, source, "short-1")
    assert first == tmp_path / "Davnai Studio" / "Finished" / "talk - short-1.mp4" and first.read_bytes() == b"one" and not made.exists()
    made.write_bytes(b"two")
    assert davnai.file_final(made, project, source, "short-1") == first and first.read_bytes() == b"two"
    other = tmp_path / "Davnai Studio" / "Projects" / "talk.mp4 (2).davnai"
    other.mkdir()
    (other / "x.mp4").write_bytes(b"three")
    assert davnai.file_final(other / "x.mp4", other, source, "short-1").name == "talk - short-1 (2).mp4"
    assert sorted(p.name for p in (tmp_path / "Davnai Studio" / "Finished").iterdir()) == ["talk - short-1 (2).mp4", "talk - short-1.mp4"]


def test_storyboard_beats_are_described_for_the_person_and_follow_whole_sentences():
    """Owner, 2 Dec 2026: a descriptive storyboard (what you see, text on screen, why, a summary) and no half-sentence beats."""
    words = [[w, i * 0.4, i * 0.4 + 0.35] for i, w in enumerate("They invest seven thousand every year for thirty years. Then they wait.".split())]
    words[8] = ["years.", 4.6, 4.9]
    lines = [{"id": 1, "start": 0.0, "end": 3.1, "words": words[:8]}, {"id": 2, "start": 3.2, "end": 3.5, "words": [words[8]]}, {"id": 3, "start": 4.0, "end": 5.0, "words": words[9:]}]
    beats = [_beat([1, 1], job="setup"), _beat([2, 2], kind="talk", graphic="none: tail", broll="none: tail"), _beat([3, 3], kind="type")]
    errors, warnings, _ = davnai.check_direction(beats, lines, [1, 2, 3], {"story": "Two people invest the same money and wait.", "music": "calm piano"})
    assert any("Beat 2 is the 0.3s end of the sentence in beat 1" in e for e in errors)
    errors, _, _ = davnai.check_direction([_beat([1, 2], see="a card")], lines, [1, 2], {})
    text = " ".join(errors)
    assert "write \"see\"" in text and "summary" in text
    _, warnings, _ = davnai.check_direction([_beat([1, 1], see="Words slam in behind the speaker, huge and glowing pink, one per beat across the middle of the frame until the line ends.")] * 2, lines, [1], {"story": "x y z a b c", "music": "m"})
    assert any("behind the person" in w for w in warnings)


def test_storyboard_times_follow_the_finished_video():
    by_id = {1: {"start": 0.0, "end": 2.0}, 2: {"start": 2.5, "end": 4.0}, 7: {"start": 20.0, "end": 23.0}}
    assert davnai.output_starts([1, 2, 7], by_id) == {1: 0.0, 2: 2.5, 7: 4.0}
    assert davnai.clock(68.4) == "1:08"


def test_tidy_keeps_storyboards_plans_and_newest_previews(tmp_path):
    """Owner, 2 Dec 2026: clean up project folders, keep the storyboard."""
    f = tmp_path / "talk.mp4.davnai"
    f.mkdir()
    for n in ["transcript.json", "source.json", "plan.json", "s1.beats.json", "plan_storyboard.html", "plan_storyboard_feedback.json",
              "s1_v1.plan.json", "s1_v2.plan.json", "s1_v1_preview.mp4", "s1_v2_preview.mp4", "s1_v1.ass", "s1_v2.digest", "s1_v2.timing.json",
              "s2_v1_preview.mp4", "frame-line-3.jpg", "my-notes.txt"]:
        (f / n).write_text("x")
    (f / "s1_v2_studio").mkdir()
    (f / "s1_v2_studio" / "piece.mp4").write_text("x" * 10)
    gone, kept = davnai.tidy_plan(f)
    names = sorted(p.name for p in gone)
    assert names == ["frame-line-3.jpg", "s1_v1.ass", "s1_v1_preview.mp4", "s1_v2.digest", "s1_v2.timing.json", "s1_v2_studio"]
    assert sorted(kept) == ["s1_v2_preview.mp4", "s2_v1_preview.mp4"]
    (f / "finals.json").write_text(json.dumps({"s1": str(tmp_path / "Finished" / "talk - s1.mp4")}))
    done, freed, problems = davnai.tidy_folder(f)
    assert problems == [] and not (f / "s1_v2_preview.mp4").exists() and (f / "s2_v1_preview.mp4").exists()
    assert all((f / n).exists() for n in ["plan_storyboard.html", "s1.beats.json", "s1_v2.plan.json", "transcript.json", "my-notes.txt"])


def test_dashboard_shows_finished_projects_and_waiting(tmp_path, monkeypatch):
    root = tmp_path / "Davnai Studio"
    monkeypatch.setattr(davnai, "STUDIO_DIR", root)
    monkeypatch.setattr(davnai, "sandboxed", lambda: False)
    davnai.ensure_studio()
    (root / "Finished" / "talk - s1.mp4").write_bytes(b"v")
    (root / "Recordings" / "new one.mov").write_bytes(b"v")
    proj = root / "Projects" / "talk.mp4.davnai"
    proj.mkdir()
    (proj / "plan_storyboard.html").write_text("x")
    page = davnai.refresh_dashboard()
    html = page.read_text()
    assert page.name == "Davnai Dashboard.html" and "Finished/talk%20-%20s1.mp4" in html and "new one.mov" in html
    assert "Storyboard to approve" in html and "Projects/talk.mp4.davnai/plan_storyboard.html" in html


def test_dashboard_marks_uploads_and_the_video_just_made(tmp_path, monkeypatch):
    root = tmp_path / "Davnai Studio"
    monkeypatch.setattr(davnai, "STUDIO_DIR", root)
    monkeypatch.setattr(davnai, "BRAND_DIR", tmp_path / "home" / "brand")
    monkeypatch.setattr(davnai, "sandboxed", lambda: False)
    davnai.ensure_studio()
    final = root / "Finished" / "talk - s1.mp4"
    final.write_bytes(b"v")
    proj = root / "Projects" / "talk.mp4.davnai"
    proj.mkdir()
    (proj / "finals.json").write_text(json.dumps({"s1": str(final)}))
    davnai.record_upload(final, "1234")
    html = davnai.dashboard_html(root, highlight=final.name)
    data = json.loads(html.split("var D=", 1)[1].split(",tab=", 1)[0])
    assert data["highlight"] == "talk - s1.mp4" and data["finished"][0]["davnai"] == "1234" and data["projects"][0]["finished"]


# ---- ready-made styles

def test_styles_reference_matches_the_script():
    ref = Path(davnai.__file__).resolve().parent.parent / "reference" / "styles.md"
    assert ref.read_text(encoding="utf-8") == davnai.styles_markdown() + "\n", "run: python3 -c 'import davnai; print(davnai.styles_markdown())' > reference/styles.md"


def test_every_style_is_complete_and_uses_real_names():
    themes = set(davnai.THEMES) if hasattr(davnai, "THEMES") else None
    for key, st in davnai.STYLES.items():
        for field in ("name", "for", "feel", "plan", "mix", "graphics", "broll", "camera", "sound", "music", "hook", "ending"):
            assert st.get(field) not in (None, ""), (key, field)
        assert set(st["mix"]) == {"explain", "type", "talk"}
        assert abs(sum(st["mix"].values()) - 1) < 0.11, key
        if themes:
            assert st["plan"]["theme"] in themes, key
        assert st["plan"]["look"] in davnai.LOOKS and st["plan"]["transition"] in davnai.TRANSITIONS, key


def test_style_sits_under_preferences_and_plan(monkeypatch):
    monkeypatch.setattr(davnai, "load_style", lambda: {"preferences": {"caption_words": 5}})
    cfg = davnai.with_style({"style": "bold-coach", "transition": "fade"})
    assert cfg["theme"] == "bold" and cfg["look"] == "punchy"
    assert cfg["caption_words"] == 5  # their saved preference beats the style
    assert cfg["transition"] == "fade"  # the plan beats both
    plan_cfg = davnai.with_style({}, {"style": "calm-explainer", "theme": "luxury"})
    assert "theme" not in plan_cfg and plan_cfg["look"] == "soft"  # the plan's own theme is left to win later
    monkeypatch.setattr(davnai, "load_style", lambda: {"preferences": {}})
    assert davnai.with_style({"aspect": "9:16"}) == {"aspect": "9:16"}
    with pytest.raises(davnai.Problem):
        davnai.with_style({"style": "nope"})


def test_style_mix_warnings():
    st = davnai.STYLES["money-numbers"]
    assert davnai.check_style_mix(["talk"] * 8 + ["type"], "money-numbers", st)
    assert davnai.check_style_mix(["explain"] * 5 + ["type"] * 2 + ["talk"] * 3, "money-numbers", st) == []
    assert any("big-word" in w for w in davnai.check_style_mix(["explain"] * 6 + ["talk"] * 3, "bold-coach", davnai.STYLES["bold-coach"]))


def test_plugin_version_follows_the_script():
    # Claude Code only offers an update when plugin.json's version changes, so it must move with davnai.py's VERSION.
    plugin = Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json"
    assert json.loads(plugin.read_text(encoding="utf-8"))["version"] == davnai.VERSION, "bump .claude-plugin/plugin.json"


# ---- staying up to date

def _pack(files: dict, extra=None) -> bytes:
    import io
    import tarfile
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        if extra:
            extra(tar)
    return buf.getvalue()


def _updates(monkeypatch, tmp_path, live, tgz, sha=None):
    import hashlib
    calls = []
    info = json.dumps({"version": live, "sha256": sha or hashlib.sha256(tgz).hexdigest()}).encode()

    def fake_http(url, timeout=120, **_):
        calls.append(url)
        return (200, {}, info) if url.endswith(".json") else (200, {}, tgz)
    monkeypatch.setattr(davnai, "http", fake_http)
    monkeypatch.setattr(davnai, "UPDATE_STATE", tmp_path / "update.json")
    monkeypatch.setattr(davnai, "BACKUP_DIR", tmp_path / "backup")
    monkeypatch.setattr(davnai, "ENGINE_HOME", tmp_path / "engine" / "fx.py")
    monkeypatch.setattr(davnai, "load_style", lambda: {"preferences": {}})
    monkeypatch.delenv("DAVNAI_NO_UPDATE", raising=False)
    monkeypatch.delenv("DAVNAI_SITE", raising=False)
    return calls


def test_versions_compare_as_numbers():
    assert davnai.version_tuple("3.10.0") > davnai.version_tuple("3.9.9")
    assert davnai.version_tuple("x") == (0,)


def test_update_package_refuses_unsafe_entries():
    import tarfile
    with pytest.raises(davnai.Problem):
        davnai.safe_members(_pack({"../evil.py": b"x"}))

    def link(tar):
        info = tarfile.TarInfo("skills/link")
        info.type = tarfile.SYMTYPE
        info.linkname = "/etc/passwd"
        tar.addfile(info)
    with pytest.raises(davnai.Problem):
        davnai.safe_members(_pack({"a.txt": b"x"}, link))
    assert davnai.safe_members(_pack({"skills/a.md": b"hi"}))["skills/a.md"][0] == b"hi"


def test_install_layouts(tmp_path):
    pack = tmp_path / "pack"
    (pack / ".claude-plugin").mkdir(parents=True)
    (pack / ".claude-plugin" / "plugin.json").write_text("{}")
    script = pack / "skills" / "davnai-video" / "scripts" / "davnai.py"
    script.parent.mkdir(parents=True)
    script.write_text("")
    (pack / "skills" / "davnai-video" / "SKILL.md").write_text("")
    assert davnai.install_layout(script) == ("pack", pack)
    codex = tmp_path / "codex" / "davnai-video" / "scripts" / "davnai.py"
    codex.parent.mkdir(parents=True)
    codex.write_text("")
    (codex.parent.parent / "SKILL.md").write_text("")
    assert davnai.install_layout(codex) == ("skills", tmp_path / "codex")
    one = tmp_path / "Downloads" / "davnai.py"
    one.parent.mkdir()
    one.write_text("")
    assert davnai.install_layout(one) == ("script", one.parent)
    files = {"skills/davnai-video/SKILL.md": (b"new", 0o644), "skills/davnai-posts/SKILL.md": (b"p", 0o644), "README.md": (b"r", 0o644),
             "skills/davnai-video/scripts/davnai.py": (b"py", 0o644)}
    assert {p for p, _, _ in davnai.update_plan(files, "skills", tmp_path / "codex")} == {tmp_path / "codex" / "davnai-video" / "SKILL.md", tmp_path / "codex" / "davnai-video" / "scripts" / "davnai.py"}
    assert [p for p, _, _ in davnai.update_plan(files, "script", one.parent)] == [one.parent / "davnai.py"]
    assert len(davnai.update_plan(files, "pack", pack)) == 4


def test_newer_skill_is_installed_and_old_files_kept(monkeypatch, tmp_path):
    target = tmp_path / "pack"
    (target / "skills" / "davnai-video").mkdir(parents=True)
    (target / "skills" / "davnai-video" / "SKILL.md").write_text("old steps")
    tgz = _pack({"skills/davnai-video/SKILL.md": b"new steps", ".claude-plugin/plugin.json": b'{"version": "99.0.0"}'})
    calls = _updates(monkeypatch, tmp_path, "99.0.0", tgz)
    monkeypatch.setattr(davnai, "install_layout", lambda script=None: ("pack", target))
    out = davnai.check_for_update()
    assert "Updated the Davnai skill" in out[0] and "read SKILL.md" in out[1]
    assert (target / "skills" / "davnai-video" / "SKILL.md").read_text() == "new steps"
    assert [p.read_text() for p in (tmp_path / "backup").rglob("SKILL.md")] == ["old steps"]
    assert calls[0] == "https://davnai.com/skills/davnai-skills.json"
    # checked again within the hour: no network at all
    n = len(calls)
    assert davnai.check_for_update(quiet=True) == [] and len(calls) == n


def test_bad_download_changes_nothing(monkeypatch, tmp_path):
    target = tmp_path / "pack"
    (target / "skills").mkdir(parents=True)
    (target / "skills" / "a.md").write_text("old")
    tgz = _pack({"skills/a.md": b"new"})
    _updates(monkeypatch, tmp_path, "99.0.0", tgz, sha="0" * 64)
    monkeypatch.setattr(davnai, "install_layout", lambda script=None: ("pack", target))
    out = davnai.check_for_update()
    assert "didn't check out" in out[0]
    assert (target / "skills" / "a.md").read_text() == "old"


def test_up_to_date_switched_off_and_check_only(monkeypatch, tmp_path):
    tgz = _pack({"a": b"x"})
    _updates(monkeypatch, tmp_path, davnai.VERSION, tgz)
    assert "up to date" in davnai.check_for_update(force=True)[0]
    assert davnai.check_for_update(force=True, quiet=True) == []
    _updates(monkeypatch, tmp_path, "99.0.0", tgz)
    assert "run python davnai.py update" in davnai.check_for_update(apply=False, force=True)[0]
    monkeypatch.setenv("DAVNAI_NO_UPDATE", "1")
    assert davnai.check_for_update(force=True, quiet=True) == []


# ---- dashboard: Open video location

def test_reveal_commands_never_open_the_file_itself(tmp_path):
    f = tmp_path / "Finished" / "a.mp4"
    assert davnai.reveal_command(f, "win32") == ["explorer", f"/select,{f}"]
    assert davnai.reveal_command(f, "darwin") == ["open", "-R", str(f)]
    assert davnai.reveal_command(f, "linux") == ["xdg-open", str(f.parent)]


def test_helper_only_shows_files_inside_davnai_studio(tmp_path):
    root = tmp_path / "Davnai Studio"
    (root / "Finished").mkdir(parents=True)
    inside = root / "Finished" / "a.mp4"
    inside.write_bytes(b"x")
    outside = tmp_path / "secret.txt"
    outside.write_text("x")
    assert davnai.helper_allows(str(inside), root) == inside.resolve()
    assert davnai.helper_allows(str(outside), root) is None
    assert davnai.helper_allows(str(root / "Finished" / ".." / ".." / "secret.txt"), root) is None
    assert davnai.helper_allows(str(root / "Finished" / "missing.mp4"), root) is None
    assert davnai.helper_allows(str(root), root) is None


def test_helper_server_needs_the_secret_code(tmp_path):
    import threading
    import urllib.parse
    root = tmp_path / "Davnai Studio"
    (root / "Finished").mkdir(parents=True)
    video = root / "Finished" / "talk - short-1.mp4"
    video.write_bytes(b"x")
    shown = []
    server = davnai.make_helper_server(0, "s" * 32, root, reveal=shown.append)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        def get(path):
            code, headers, body = davnai.http(f"http://127.0.0.1:{port}{path}", timeout=5)
            return code, json.loads(body or b"{}"), headers
        assert get("/ping")[1]["davnai"] == davnai.VERSION
        p = urllib.parse.quote(str(video))
        assert get(f"/open?t=wrong&p={p}")[0] == 403 and shown == []
        assert get(f"/open?t={'s' * 32}&p={urllib.parse.quote(str(tmp_path))}")[0] == 404 and shown == []
        code, body, headers = get(f"/open?t={'s' * 32}&p={p}")
        assert code == 200 and body["ok"] and shown == [video.resolve()]
        assert headers.get("Access-Control-Allow-Origin") == "*"
    finally:
        server.shutdown()


def test_dashboard_page_carries_the_helper_and_the_button(tmp_path):
    root = davnai.ensure_studio()
    html = davnai.dashboard_html(root)
    info = json.loads((tmp_path / "helper.json").read_text())
    assert info["token"] in html and str(info["port"]) in html
    assert "Open video location" in html and "Copy file location" not in html
    assert davnai.helper_info() == info  # the code is made once and kept
    assert davnai.start_helper() is False  # switched off in tests (and in the desktop app's sandbox)


def test_blocked_connection_is_told_apart_from_a_network_drop():
    import socket
    import urllib.error
    assert davnai.blocked_reason(urllib.error.URLError(OSError("Tunnel connection failed: 403 Forbidden")))
    assert davnai.blocked_reason(urllib.error.URLError(socket.gaierror(-2, "Name or service not known")))
    assert not davnai.blocked_reason(urllib.error.URLError(ConnectionResetError("Connection reset by peer")))
    assert not davnai.blocked_reason(TimeoutError("timed out"))


def test_upload_stops_at_once_when_davnai_cant_be_reached(tmp_path, capsys, monkeypatch):
    import urllib.error
    f = tmp_path / "final.mp4"
    f.write_bytes(b"x" * 30)
    calls = []

    def blocked(url, *a, **k):
        calls.append(url)
        raise urllib.error.URLError(OSError("Tunnel connection failed: 403 Forbidden"))

    monkeypatch.setattr(davnai, "http", blocked)
    monkeypatch.setattr(davnai.time, "sleep", lambda s: None)
    raw = json.dumps({"v": "vid", "p": "pass", "s": 10, "n": 3, "b": 30, "u": "https://davnai.com"})
    assert davnai.main(["upload", str(f), base64.urlsafe_b64encode(raw.encode()).decode()]) == 1
    err = capsys.readouterr().err
    assert len(calls) == 1  # no retries, no other parts
    assert "Don't call upload_from_computer again" in err
    assert "new ticket" not in err


def test_upload_after_network_drops_keeps_the_same_ticket(tmp_path, capsys, monkeypatch):
    f = tmp_path / "final.mp4"
    f.write_bytes(b"x" * 10)

    def drop(url, *a, **k):
        raise ConnectionResetError("Connection reset by peer")

    monkeypatch.setattr(davnai, "http", drop)
    monkeypatch.setattr(davnai.time, "sleep", lambda s: None)
    raw = json.dumps({"v": "vid", "p": "pass", "s": 10, "n": 1, "b": 10, "u": "https://davnai.com"})
    assert davnai.main(["upload", str(f), base64.urlsafe_b64encode(raw.encode()).decode()]) == 1
    err = capsys.readouterr().err
    assert "same upload command" in err and "don't ask Davnai for a new one" in err


def test_upload_takes_several_file_and_ticket_pairs(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(davnai, "upload_one", lambda f, t: sent.append((Path(f).name, t)))
    a, b = tmp_path / "a.mp4", tmp_path / "b.mp4"
    assert davnai.main(["upload", str(a), "T1", str(b), "T2"]) == 0
    assert sent == [("a.mp4", "T1"), ("b.mp4", "T2")]
    assert davnai.main(["upload", str(a), "T1", str(b)]) == 1
