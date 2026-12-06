---
name: effects
description: Add Davnai video effects to a clip by name, the quick way. "/effects spotlight", "/effects glass", "/effects article", "/effects phone". Use when the person types /effects, or asks for a named effect (spotlight, glass widgets, words behind me, checklist, settings switches, news article, essay page, phone player, magazine cover...) on a video on this computer.
argument-hint: "[effect name, e.g. spotlight, glass, article, phone] [optional: when, e.g. when I say the price]"
---

# /effects: one clip, any effect by name

The person asked for: **$ARGUMENTS**

This is the quick road through the `davnai-video` skill (in this pack at `skills/davnai-video`; the script is its `scripts/davnai.py`). Without the skill pack, Davnai's `get_editing_guide` is the same guide: download the script it names and run `setup --site <the address it gives>`, which also brings the effects engine. Its rules still apply: never change the original, pick transcript lines (never write times), show a preview before the final, ask before uploading.

## Steps

1. **Which effect.** Nothing asked for: run `python davnai.py effects` and offer a short pick (spotlight, glass, behind, checklist, toggles, article, essay, phone, cover, comment box), then wait. A word: run `python davnai.py effects <word>`. One match: use it. Several: list them in one line and ask. Short names work in the plan as they are (`glass` is `glass-widgets`, `article` is `news-article`, `phone` is `phone-player`, `toggles` is `settings-toggles`).
   Several names at once (`/effects glass spotlight phone`) means one of each, at different moments, in that order.
2. **Which clip.** The video they attached or named. Otherwise the newest file in Davnai Studio's `Recordings` (`python davnai.py workspace`). Ask once if it isn't clear. No video yet: tell them exactly where to put it (the full `Recordings` folder that `workspace` prints, in plain words), offer to open it, and wait. In the Claude desktop app's chat, the clip must be in a folder they added, and the project goes next to it (`<video name>.davnai`) and the final into a `Finished` folder beside it: tell them where, in their words.
3. **Get ready (once per computer and per video).** `python davnai.py check` (and `setup --yes` after asking, if the studio effects aren't ready), the Brand Kit (`get_brand_files`, then `python davnai.py brand "<url>"`) for their name, handle and colours, then `python davnai.py transcribe "<video>"`.
4. **When.** Where they said ("when I say the price"), otherwise the line where it fits: the hook for spotlight or an article, a list for checklist or toggles, a claim or result for glass widgets, the call to action for comment box or the Follow tap. One or two lines each (1.5 to 4 seconds).
5. **The plan.** If the video already has a `plan.json`, add the effects to its output's `"fx"`. Otherwise write a small one in the project folder: one output, the video's own shape, every line kept, captions on, `"direction": "skip"` (a simple effects edit), and the effects:
   ```json
   { "source": "talk.mp4", "outputs": [{ "name": "effects", "aspect": "9:16", "keep": [[1, 40]], "captions": true, "direction": "skip",
     "fx": [{ "type": "studio", "effect": "spotlight", "text": "FREE", "lines": [3, 3] }] }] }
   ```
   Fill the words from what they say in that moment (a headline for `news-article` and `essay-page` with the key words in `hl`, rows for `settings-toggles` and `phone-player`, the word for `spotlight` and `behind`). Options for each: the davnai-video skill's `reference/studio.md` and `reference/effects.md`.
6. **Preview, then final.** `python davnai.py render "<plan.json>"`, look at a still of each effect (`python davnai.py frame`), fix anything covering the face, show the person, and make the final (`render --final`) only when they say so. They want 4K: add `"resolution": "4k"` to the output (best from a 4K recording; the final takes longer).
7. **Upload and post.** Ask first. Then `probe`, Davnai's `upload_from_computer`, `python davnai.py upload "<final>" "<ticket>"`, and posts with `create_posts`.
