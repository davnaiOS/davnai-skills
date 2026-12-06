"""Builds gallery/: a still and a short clip of every theme, effect, studio effect, motion graphic, card, transition,
colour look and caption animation, made by davnai.py itself on a sample video, so people can see each one before they
ask for it. The sample presenter is an AI-made, fictional person (gallery/sample/presenter.jpg).

    python tools/build_gallery.py                 # everything still missing
    python tools/build_gallery.py --only effects/behind motion/card-stat --force
    python tools/build_gallery.py --pages         # only rewrite gallery/README.md and gallery/index.html

Needs what `davnai.py setup` installs (ffmpeg, the studio engine and models, HyperFrames). Then run
tools/build_library.py so each library page shows its picture."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "davnai-video" / "scripts" / "davnai.py"
sys.path.insert(0, str(SCRIPT.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import davnai  # noqa: E402

GALLERY = ROOT / "gallery"
PRESENTER = GALLERY / "sample" / "presenter.jpg"
CLIP_SECONDS = 3.0
WIDTH = 360  # stills and clips are 360 x 640: small enough for the repository, clear enough to judge

# The sample's words, one line each (the transcript is written from these, so line numbers are fixed).
SCRIPT_LINES = [
    "Here are three mistakes that are costing you views.",
    "Number one, you start way too slow.",
    "Your hook has to land in two seconds.",
    "Number two, nobody can read your captions.",
    "Make them big, short and easy to follow.",
    "Number three, you never ask for anything.",
    "Tell people exactly what to do next.",
    "I grew from zero to ten thousand followers this way.",
    "Save this so you don't forget it.",
    "And follow for more tips every single week.",
]
WORD, GAP = 0.34, 0.45  # seconds per word and between lines

CATEGORIES = [  # folder, heading, what it shows
    ("themes", "Themes", "The same three lines in each theme (Brand Kit colours replace the theme's own)."),
    ("effects", "Signature effects", "Each effect on one line of the sample."),
    ("studio", "Studio effects", "Each studio effect with its default options."),
    ("motion", "Motion graphics", "Each graphic in the clean theme."),
    ("cards", "Floating cards", "Every kind of floating card (`\"type\": \"card\"`)."),
    ("transitions", "Transitions", "The join between two lines."),
    ("looks", "Colour looks", "Each look on the same shot."),
    ("captions", "Caption animations", "Each way captions come in."),
]


def sample_words() -> list[list]:
    words, t = [], 0.4
    for line in SCRIPT_LINES:
        for w in line.split():
            words.append([w, round(t, 2), round(t + WORD - 0.04, 2)])
            t += WORD
        t += GAP
    return words


def make_sample(work: Path) -> Path:
    """A 1080 x 1920 talking-head clip from the presenter picture (a slow push and sway so it reads as video), with a
    transcript of SCRIPT_LINES. Silent: the gallery clips have no sound."""
    words = sample_words()
    seconds = words[-1][2] + 1.0
    video = work / "sample.mp4"
    if not video.exists():
        # From line 6 on, a closer shot (like a second camera), so transitions between lines 1 and 7 can be seen.
        cut = davnai.split_lines(words)[5]["start"] - GAP / 2
        sway = "x='iw/2-(iw/zoom/2)+12*sin(2*PI*on/210)':y='ih/2-(ih/zoom/2)'"
        vf = (f"scale=1188:2112,split[a][b];[a]zoompan=z='1.02+0.02*sin(2*PI*on/150)':{sway}:d=1:s=1080x1920:fps=30,trim=0:{cut:.2f}[w];"
              f"[b]zoompan=z='1.45+0.02*sin(2*PI*on/150)':x='iw/2-(iw/zoom/2)+12*sin(2*PI*on/210)':y='ih*0.36-(ih/zoom/2)':d=1:s=1080x1920:fps=30,"
              f"trim={cut:.2f},setpts=PTS-STARTPTS[c];[w][c]concat=n=2:v=1,format=yuv420p")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-i", str(PRESENTER), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                        "-t", f"{seconds:.2f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-shortest", str(video)], check=True)
    folder = davnai.workdir(video)
    st = video.stat()
    lines = davnai.split_lines(words)
    assert len(lines) == len(SCRIPT_LINES), f"the sample should split into {len(SCRIPT_LINES)} lines, not {len(lines)}"
    (folder / "transcript.json").write_text(json.dumps({"source": video.name, "stamp": {"size": st.st_size, "mtime": int(st.st_mtime)},
                                                        "seconds": seconds, "lines": lines}), encoding="utf-8")
    for n, colour in enumerate(("#5b4bdb", "#ff6b5b", "#1d9e75", "#f2b705"), 1):  # pictures for carousel, cycle, orbit
        pic = work / f"pic{n}.jpg"
        if not pic.exists():
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=720x1280", "-vf",
                            f"drawbox=x=60:y=60:w=600:h=1160:color=white@0.18:t=fill,drawbox=x=120:y=900:w=480:h=40:color=white@0.6:t=fill,"
                            f"drawbox=x=120:y=980:w=320:h=40:color=white@0.4:t=fill", "-frames:v", "1", str(pic)], check=True)
    (work / "burst.html").write_text("""<div class="burst" style="position:absolute;left:50%;top:22%;transform:translateX(-50%);font-size:160px">💥</div>
<script>registerDavnai(function (tl, root, start, duration, BRAND) {
  var el = root.querySelector(".burst");
  tl.from(el, { scale: 0, rotation: -90, duration: 0.5, ease: "back.out(3)" }, start);
  tl.to(el, { autoAlpha: 0, duration: 0.3 }, start + duration - 0.3);
});</script>""", encoding="utf-8")
    return video


def pics(work: Path) -> list[str]:
    return [str(work / f"pic{n}.jpg") for n in range(1, 5)]


def with_lines(item: dict, a: int, b: int | None = None) -> dict:
    item = {k: v for k, v in item.items() if k not in ("lines", "at", "seconds", "all")}
    return {**item, "lines": [a, b or a]}


def items(work: Path) -> dict[str, dict]:
    """Every gallery entry: its plan output (lines from the sample) and where its window starts (line number)."""
    import build_library as lib  # noqa: PLC0415  the same descriptions and example lines as the library pages

    out: dict[str, dict] = {}
    base = {"aspect": "9:16", "direction": "skip", "theme": "clean"}
    for name in davnai.THEMES:
        out[f"themes/{name}"] = {"cfg": {**base, "theme": name, "keep": [[1, 3]], "captions": True, "hook_text": "3 mistakes costing you views"}, "line": 2}
    for key, (_title, _what, _when, plan) in lib.EFFECTS.items():
        if key == "studio":
            continue
        fx = json.loads(plan)
        if key == "cycle":
            fx["images"] = pics(work)
        fx = with_lines(fx, 2) if key != "grain" else {"type": "grain", "all": True}
        out[f"effects/{key}"] = {"cfg": {**base, "keep": [[1, 3]], "fx": [fx]}, "line": 2}
    for key in davnai.studio_effects():
        fx = {"type": "studio", "effect": key, "lines": [2, 3]}
        if key in ("orbit", "noise", "check-pills", "profile-wall"):
            fx["images"] = pics(work)
        out[f"studio/{key}"] = {"cfg": {**base, "keep": [[1, 4]], "fx": [fx]}, "line": 2, "still": 2.2}  # studio effects build up over the moment
    for key, (_title, _what, plan) in lib.MOTION.items():
        m = json.loads(plan)
        if key == "card":
            continue
        if key in ("carousel",):
            m["images"] = pics(work)
        if key == "custom":
            m["html"] = str(work / "burst.html")
        if key == "flythrough":
            m["chapters"] = [{"text": "Start fast", "line": 2}, {"text": "Big captions", "line": 3}, {"text": "Ask for it", "line": 4}]
            out[f"motion/{key}"] = {"cfg": {**base, "keep": [[1, 4]], "motion": [m]}, "line": 1, "start": True}
            continue
        if key in ("end_screen", "block"):
            out[f"motion/{key}"] = {"cfg": {**base, "keep": [[9, 10]], "motion": [m]}, "line": 10, "end": True}
            continue
        out[f"motion/{key}"] = {"cfg": {**base, "keep": [[1, 4]], "motion": [with_lines(m, 2, 3)]}, "line": 2}
    cards = {
        "stat": {"value": 10000, "suffix": "+", "label": "followers", "chip": "in 6 months"},
        "rank": {"number": 1, "of": 3, "name": "Start fast", "sub": "the hook"},
        "follow": {"name": "Ada Obi", "text": "Tips every week"},
        "checklist": {"title": "Before you post", "items": ["Hook in 2 s", "Big captions", "Ask for it"]},
        "steps": {"title": "3 fixes", "items": ["Start fast", "Big captions", "Ask for it"]},
        "chat": {"name": "Ada", "messages": [{"from": "them", "text": "Why no views?"}, {"from": "me", "text": "Your hook is slow"}]},
        "comment": {"name": "sam.makes", "text": "This fixed my reels", "likes": "2.4K"},
        "notification": {"app": "Davnai", "title": "New follower", "text": "sam.makes followed you", "time": "now"},
        "bars": {"title": "Views", "bars": [{"label": "Before", "value": 800, "text": "800"}, {"label": "After", "value": 12000, "text": "12K", "highlight": True}]},
        "compare": {"title": "Your hook", "left": {"label": "Slow", "value": "8 s", "good": False}, "right": {"label": "Fast", "value": "2 s", "good": True}},
        "price": {"item": "Course", "price": "$0", "note": "free this week"},
        "search": {"text": "how to get more views"},
        "progress": {"label": "Goal", "value": 72, "suffix": "%"},
    }
    assert set(cards) == set(davnai.CARD_KINDS), "show every card kind"
    for kind, fields in cards.items():
        out[f"cards/{kind}"] = {"cfg": {**base, "keep": [[1, 4]], "motion": [{"type": "card", "kind": kind, **fields, "lines": [2, 3]}]}, "line": 2}
    for name in davnai.TRANSITIONS:
        out[f"transitions/{name}"] = {"cfg": {**base, "keep": [[1, 1], [7, 7]], "transition": name, "theme": "minimal"}, "join": True}
    for name in davnai.LOOKS:
        out[f"looks/{name}"] = {"cfg": {**base, "keep": [[1, 2]], "look": name, "theme": "minimal"}, "line": 1}
    for name in lib.ANIMS:
        out[f"captions/{name}"] = {"cfg": {**base, "keep": [[1, 3]], "captions": True, "caption_animation": name}, "line": 2}
    return out


def window(entry: dict, preview: Path, lines: dict[int, dict]) -> tuple[float, float]:
    """Where the clip starts and where the still is taken, in seconds of the preview."""
    total = davnai.probe(preview)["seconds"]
    if entry.get("start"):
        start = 0.0
    elif entry.get("end"):
        start = max(0.0, total - CLIP_SECONDS)
    elif entry.get("join"):
        start = max(0.0, lines[1]["end"] - lines[1]["start"] - 1.2)
    else:
        keep_start = lines[entry["cfg"]["keep"][0][0]]["start"]
        start = max(0.0, lines[entry["line"]]["start"] - keep_start - 0.3)
    start = min(start, max(0.0, total - CLIP_SECONDS))
    return start, min(total - 0.05, start + (entry.get("still", 1.2) if not entry.get("join") else 1.35))  # a join: during the change


def render_one(key: str, entry: dict, sample: Path, work: Path, env: dict, reuse_previews: bool = False) -> str:
    name = key.replace("/", "-")
    folder = davnai.workdir(sample)
    plan = folder / f"{name}.json"
    plan.write_text(json.dumps({"source": sample.name, "outputs": [{"name": name, **entry["cfg"]}]}), encoding="utf-8")
    reuse = reuse_previews and sorted(folder.glob(f"{name}_v*_preview.mp4"))
    for old in [] if reuse else folder.glob(f"{name}_v*_preview.mp4"):
        old.unlink()
    proc = subprocess.CompletedProcess([], 0, "") if reuse else subprocess.run([sys.executable, str(SCRIPT), "render", str(plan), "--only", name, "--force"], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace", timeout=1800)
    previews = sorted(folder.glob(f"{name}_v*_preview.mp4"))
    if proc.returncode != 0 or not previews:
        return f"✗ {key}: " + " | ".join(proc.stdout.strip().splitlines()[-3:])
    lines = {ln["id"]: ln for ln in json.loads((folder / "transcript.json").read_text(encoding="utf-8"))["lines"]}
    start, still_at = window(entry, previews[-1], lines)
    dest = GALLERY / key
    dest.parent.mkdir(parents=True, exist_ok=True)
    scale = f"scale={WIDTH}:-2:flags=lanczos"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{still_at:.2f}", "-i", str(previews[-1]), "-frames:v", "1", "-vf", scale, "-q:v", "4",
                    str(dest.with_suffix(".jpg"))], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{start:.2f}", "-t", f"{CLIP_SECONDS}", "-i", str(previews[-1]), "-an", "-vf", f"{scale},fps=24",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dest.with_suffix(".mp4"))], check=True)
    return f"✓ {key}"


def title_of(key: str) -> tuple[str, str]:
    """The entry's name and its library page (relative to gallery/)."""
    import build_library as lib  # noqa: PLC0415
    cat, name = key.split("/", 1)
    if cat == "themes":
        return name, f"../library/themes/{name}.md"
    if cat == "effects":
        return lib.EFFECTS[name][0], f"../library/effects/{name}.md"
    if cat == "studio":
        return name, "../library/studio.md"
    if cat == "motion":
        return lib.MOTION[name][0], f"../library/motion/{name}.md"
    if cat == "cards":
        return f"{name} card", "../library/motion/card.md"
    return name, f"../library/{cat}.md"


def write_pages(keys: list[str]) -> None:
    """gallery/README.md (pictures that open the clip, for GitHub) and gallery/index.html (plays every clip, for a copy on this computer)."""
    have = [k for k in keys if (GALLERY / k).with_suffix(".jpg").exists()]
    md = ["# Gallery", "", "A still and a 3-second clip of everything the Davnai skill can put in a video, made by `davnai.py` itself on a sample video.",
          "Click a picture to play its clip. On your computer, open [index.html](index.html) to watch them all play.", "",
          "The presenter is an AI-made, fictional person. Your own video, Brand Kit colours and fonts replace everything you see here.", ""]
    html_sections = []
    for folder, heading, about in CATEGORIES:
        mine = [k for k in have if k.startswith(folder + "/")]
        if not mine:
            continue
        md += [f"## {heading} ({len(mine)})", "", about, ""]
        cells = []
        for k in mine:
            title, page = title_of(k)
            cells.append(f'<a href="{k}.mp4"><img src="{k}.jpg" width="160" alt="{escape(title)}"></a><br><a href="{page}">{escape(title)}</a>')
        for i in range(0, len(cells), 4):
            row = cells[i:i + 4]
            md.append("| " + " | ".join(row) + " |")
            if i == 0:
                md.append("|" + "---|" * len(row))
        md.append("")
        cards = "".join(f'<figure><video src="{k}.mp4" poster="{k}.jpg" muted loop playsinline preload="none"></video>'
                        f'<figcaption><a href="{title_of(k)[1]}">{escape(title_of(k)[0])}</a></figcaption></figure>' for k in mine)
        html_sections.append(f'<section id="{folder}"><h2>{escape(heading)} <span>{len(mine)}</span></h2><p>{escape(about.replace("`", ""))}</p><div class="grid">{cards}</div></section>')
    (GALLERY / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    nav = "".join(f'<a href="#{f}">{escape(h)}</a>' for f, h, _ in CATEGORIES if any(k.startswith(f + "/") for k in have))
    (GALLERY / "index.html").write_text(GALLERY_PAGE.replace("__NAV__", nav).replace("__SECTIONS__", "".join(html_sections)).replace("__COUNT__", str(len(have))), encoding="utf-8")


GALLERY_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Davnai skill gallery</title><style>
body{margin:0;font-family:system-ui,Arial,sans-serif;background:#f6f6f8;color:#111}
header{position:sticky;top:0;z-index:2;background:#fff;box-shadow:0 1px 6px rgba(0,0,0,.08);padding:14px 24px}
header h1{margin:0;font-size:22px}header p{margin:4px 0 8px;color:#555;font-size:14px}nav{display:flex;flex-wrap:wrap;gap:6px}
nav a{font-size:13px;color:#5b4bdb;text-decoration:none;border:1px solid #d9d4fb;border-radius:999px;padding:4px 10px}
main{padding:8px 24px 40px}h2{margin:28px 0 4px}h2 span{font-weight:400;color:#888;font-size:15px}section>p{margin:0 0 12px;color:#555;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px}
figure{margin:0;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.08)}
video{display:block;width:100%;aspect-ratio:9/16;background:#000;object-fit:cover;cursor:pointer}
figcaption{padding:8px 10px;font-size:13px}figcaption a{color:#111;text-decoration:none}figcaption a:hover{text-decoration:underline}
</style></head><body><header><h1>Davnai skill gallery</h1>
<p>__COUNT__ themes, effects and graphics, made by davnai.py on a sample video (the presenter is AI-made). Hover or tap to play; the name opens its page.</p>
<nav>__NAV__</nav></header><main>__SECTIONS__</main>
<script>document.querySelectorAll("video").forEach(function(v){
v.addEventListener("mouseenter",function(){v.play();});v.addEventListener("mouseleave",function(){v.pause();});
v.addEventListener("click",function(){v.paused?v.play():v.pause();});});</script></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", help="entries such as effects/behind or a whole folder such as studio")
    ap.add_argument("--force", action="store_true", help="make them again even if they exist")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--pages", action="store_true", help="only rewrite README.md and index.html")
    ap.add_argument("--reuse", action="store_true", help="take the still and clip again from the previews already in --work (no rendering)")
    ap.add_argument("--work", help="folder for the sample and renders (default: a temporary folder)")
    args = ap.parse_args()
    work = Path(args.work or tempfile.mkdtemp(prefix="davnai-gallery-")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "DAVNAI_STUDIO": str(work / "studio")}
    os.environ.update(env)
    davnai.STUDIO_DIR = work / "studio"
    entries = items(work)
    if not args.pages:
        sample = make_sample(work)
        todo = [k for k in entries if (not args.only or any(k == o or k.startswith(o.rstrip("/") + "/") for o in args.only))
                and (args.force or not (GALLERY / k).with_suffix(".mp4").exists())]
        print(f"Making {len(todo)} of {len(entries)} gallery entries in {work} ...", flush=True)
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            for line in pool.map(lambda k: render_one(k, entries[k], sample, work, env, args.reuse), todo):
                print(line, flush=True)
    write_pages(list(entries))
    print(f"Wrote {GALLERY / 'README.md'} and {GALLERY / 'index.html'}")
    if not args.work:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
