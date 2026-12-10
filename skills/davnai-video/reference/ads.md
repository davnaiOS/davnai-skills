# Ads: hook variations in every size

For an ad you'll run on Meta, TikTok or YouTube, one finished video isn't enough: platforms pick the best of a few versions, and
each placement has its own shape and its own buttons over the picture. The ad set makes that from **one approved
output**, so the middle is edited once and only the opening and the ask change.

1. **Make and approve the main video first** (a 9:16 output, the usual storyboard and preview). That's the middle of
   every ad.
2. **Write 3 hooks and the asks (approval):** three different openings the person picks from, each a different angle:
   a problem ("Still editing for hours?"), a result ("One recording, 10 posts"), a surprise or a number. Each is a
   title (`hook_text`, under 8 words) and, if a line they said makes a better opener, those transcript lines
   (`hook_lines`). A call to action for the end card (`cta`, e.g. "Start free at davnai.com"); the same or one per
   variant. Only claims that are true; no made-up numbers, reviews or prices.
3. **Add them to the plan** and run `python davnai.py ads "<plan.json>"`:

```json
"ads": {
  "from": "short-1",
  "sizes": ["9:16", "4:5", "1:1", "16:9"],
  "safe_zone": "all",
  "variants": [
    { "name": "a", "hook_text": "Still editing for hours?", "cta": "Start free at davnai.com" },
    { "name": "b", "hook_text": "One recording. 10 posts.", "hook_lines": [12, 12], "cta": "Start free at davnai.com" },
    { "name": "c", "hook_text": "I stopped editing my videos", "cta": "Try it free" }
  ]
}
```

   It writes one output per variant and size (`ad-a-9x16`, `ad-a-4x5`, …), each a copy of the main video with that
   hook, that ask, that shape and the safe zone. Running it again replaces the earlier ad outputs.
4. **Preview the 9:16 of each variant** (`render --only ad-a-9x16 ad-b-9x16 ad-c-9x16`), show the person, then make the
   other sizes of the hooks they keep, and the finals.

**Safe zones** (`"safe_zone"` on any output, too): captions, the hook title and texts stay inside the part of the
picture the app doesn't cover. `reels` (Meta: 14% top, 35% bottom, 6% sides), `tiktok` (its In-Feed template,
including the button column on the right), `shorts`, `all` (clears every one: the default for ads) and `feed` (4:5,
1:1, 16:9 feed ads, small margins; tall zones become this one on those shapes). Floating cards and scenes keep their
own places: look at a still of each busy beat (`frame`) for anything in the bottom third or by the right edge.

**Sizes:** 9:16 for Reels, Stories, TikTok and Shorts; 4:5 for the Facebook and Instagram feed; 1:1 where 4:5 isn't
offered; 16:9 for YouTube in-stream and the right column. From a tall recording, 16:9 is a crop of the middle: check it.
