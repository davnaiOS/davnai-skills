# Davnai skills: instructions for agents

This folder holds Davnai's skills: `skills/davnai-video` (editing on this computer), `skills/davnai-posts` (writing and scheduling posts), `skills/davnai-hooks` (hook formulas) and `skills/davnai-coach` (the front door). Read the matching SKILL.md before the task. For video, follow its rules:

- Edit on this computer with `skills/davnai-video/scripts/davnai.py`. Use Davnai (the connected app, https://davnai.com/mcp) only for the Brand Kit (`get_brand_files`), the upload (`upload_from_computer`) and posting. Never call Davnai's own editing tools for an edit made here.
- Never change the original video. Pick transcript line numbers; never write times yourself.
- Show previews and wait for the person's OK before the final; ask before uploading.
- Clips and pictures: the person's own first, then free stock, then your own app's pictures; Davnai's picture tools only when asked.

Working on the skill itself: keep `SKILL.md` short (details go in `reference/`), keep `themes/*.json` the same as the script's built-in themes and run `python tools/build_library.py` after changing themes, effects, graphics or sounds (tests check both); a new or changed theme, effect, graphic, card, transition, look or caption animation also gets its gallery picture and clip (`python tools/build_gallery.py --only <folder/name> --force`, then `build_library.py` again; a test fails when one is missing), keep the script to Python's standard library plus ffmpeg (faster-whisper and fonttools are optional), and run `python skills/davnai-video/scripts/davnai.py check` after changes.
