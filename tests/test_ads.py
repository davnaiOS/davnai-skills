"""Ads in every size (owner, 9 Dec 2026): hook and call-to-action variants of one approved output, safe zones."""
import argparse
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "davnai-video" / "scripts"))
import davnai  # noqa: E402

PLAN = {
    "source": "talk.mp4",
    "outputs": [{"name": "short-1", "aspect": "9:16", "keep": [[5, 9], [14, 20]], "captions": True, "end_card": {"text": "Follow", "seconds": 2}}],
    "ads": {
        "from": "short-1",
        "variants": [
            {"name": "a", "hook_text": "Still editing for hours?", "cta": "Start free"},
            {"name": "b", "hook_text": "One recording. 10 posts.", "hook_lines": [16, 16], "cta": "Try it free"},
        ],
    },
}


def test_every_variant_in_every_size_clear_of_the_buttons():
    made, notes = davnai.ad_outputs(json.loads(json.dumps(PLAN)))
    assert [o["name"] for o in made][:4] == ["ad-a-9x16", "ad-a-4x5", "ad-a-1x1", "ad-a-16x9"]
    assert len(made) == 8
    a, b = made[0], made[4]
    assert a["hook_text"] == "Still editing for hours?" and a["end_card"] == {"text": "Start free", "seconds": 2}
    assert a["keep"] == [[5, 9], [14, 20]] and a["safe_zone"] == "all" and a["direction"] == "skip" and a["ad_of"] == "short-1"
    assert b["keep"] == [[16, 16], [5, 9], [14, 20]]  # its own opener first
    assert any("cold open" in n for n in notes)
    assert PLAN["outputs"][0].get("hook_text") is None  # the approved output isn't changed


def test_refuses_what_it_cannot_make():
    for change in ({"from": "nope"}, {"sizes": ["2:3"]}, {"variants": []}, {"safe_zone": "snap"}):
        plan = json.loads(json.dumps(PLAN))
        plan["ads"].update(change)
        with pytest.raises(davnai.Problem):
            davnai.ad_outputs(plan)
    plan = json.loads(json.dumps(PLAN))
    plan["ads"]["variants"].append({"name": "a"})
    with pytest.raises(davnai.Problem):
        davnai.ad_outputs(plan)


def test_command_replaces_earlier_ad_outputs(tmp_path):
    p = tmp_path / "plan.json"
    p.write_text(json.dumps(PLAN), encoding="utf-8")
    davnai.cmd_ads(argparse.Namespace(plan=str(p)))
    davnai.cmd_ads(argparse.Namespace(plan=str(p)))
    names = [o["name"] for o in json.loads(p.read_text(encoding="utf-8"))["outputs"]]
    assert names[0] == "short-1" and len(names) == 9 and len(set(names)) == 9


def test_safe_zones_tall_and_feed():
    assert davnai.safe_zone_of({}, 1080, 1920) is None
    assert davnai.safe_zone_of({"safe_zone": "reels"}, 1080, 1920) == {"top": 0.14, "bottom": 0.35, "left": 0.06, "right": 0.06}
    assert davnai.safe_zone_of({"safe_zone": "tiktok"}, 1080, 1350) == davnai.SAFE_ZONES["feed"]  # 4:5 is a feed shape
    with pytest.raises(davnai.Problem):
        davnai.safe_zone_of({"safe_zone": "x"}, 1080, 1920)


def test_captions_and_hook_keep_inside_the_zone(tmp_path):
    words = [["hello", 0.0, 0.4], ["there", 0.5, 0.9]]
    plain, zoned = tmp_path / "a.ass", tmp_path / "b.ass"
    cfg = {"captions": True, "hook_text": "Hi"}
    davnai.write_ass(plain, 1080, 1920, cfg, {}, words, 1.0)
    davnai.write_ass(zoned, 1080, 1920, {**cfg, "safe_zone": "tiktok"}, {}, words, 1.0)

    def style(path, name):
        line = next(x for x in path.read_text(encoding="utf-8").splitlines() if x.startswith(f"Style: {name},"))
        f = line.split(",")
        return int(f[-4]), int(f[-3]), int(f[-2])  # MarginL, MarginR, MarginV

    assert style(plain, "Davnai") == (86, 86, round(0.34 * 1920))
    assert style(zoned, "Davnai") == (round(0.11 * 1080), round(0.28 * 1080), round(0.345 * 1920))
    assert style(zoned, "Hook")[2] == round(0.125 * 1920) or style(zoned, "Hook")[2] >= round(0.12 * 1920)
