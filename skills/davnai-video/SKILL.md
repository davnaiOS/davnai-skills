---
name: davnai-video
description: Edit videos on the person's own computer the Davnai way, then post them with Davnai. Use when the person asks to edit a recording, cut pauses or mistakes, make Shorts, Reels or TikToks, add captions, or make a faceless video from stock clips and a voice-over, and wants it done here. Not for edits the person wants Davnai's own app to make.
---

# Davnai video editing on this computer

You edit with free tools on this computer (ffmpeg and a local speech-to-text model) using the `davnai.py` script. Davnai (the connected app) gives you the person's Brand Kit, takes the finished video and posts it.

## Rules

1. **Edit here, not in Davnai.** For an edit on this computer, never call Davnai's editing tools (ai_edit, make_ai_edit_video, make_shorts, find_shorts, trim_video, cut_out, split_video, join_videos, resize_video, add_captions, add_music, polish_video, add_branding, quick_tool, edit_and_post). Use Davnai only for the Brand Kit (get_brand_files), the upload (upload_from_computer) and posting. If it isn't clear where they want it edited, ask once: "Edit on your computer, or let Davnai do it?" If they say "always", save it with set_editing_place.
2. **Never change the original.** Each video gets a project folder in the person's **Davnai Studio** (`Projects/<video>.davnai`: transcript, plan, beats, storyboard, every version, the final). The script makes the folders; the person never has to.
3. **You never write times.** Pick numbered transcript lines (and word numbers inside a line). The script turns them into exact times.
4. **The person reviews before anything is final:** preview, their notes, a new version, the final only when they say it's the one, then ask before uploading. In Davnai the posts still wait for their approval.
5. **Cheapest source first** for clips and pictures: the person's own files; then free stock sites (check each site's licence); then pictures your own app can make; Davnai's make_picture only when the person asks for Davnai's.
6. **Save tokens.** Run the script and read its short output. Read the transcript once. Don't open the video files; look at one still (`davnai.py frame`) only when you must see something.

## Setup (once)

- Run `python davnai.py check`. If something is missing, ask the person ("Davnai needs ffmpeg and a speech-to-text model on your computer. Install them?"), then run `python davnai.py setup --yes`. Add `--motion` for motion graphics (it installs Node.js, HyperFrames and GSAP; a few hundred MB). On Windows, run `check` again in a new terminal after installing.
- No Python? Windows: `winget install -e --id Python.Python.3.12`; Mac: `brew install python`. Then open a new terminal. On Windows, if `python` opens the Microsoft Store or does nothing, use `py davnai.py ...` instead.
- **Their folder:** `python davnai.py workspace` shows (and the first time makes) **Davnai Studio** in their home folder: `Recordings` (videos to edit), `Projects`, `My Assets` (their B-roll, pictures, logos, music, sounds: use these first), `My Style` (`Learnings.md`) and `References` (reels they like). Tell them once where it is. "Edit my latest video" means the newest file in `Recordings` (or ask where it is).
- **Their style:** run `python davnai.py style` at the start. It shows what the person prefers (saved from earlier videos and their own `Learnings.md`); the script uses it for every video unless the plan says otherwise.
- The script is `scripts/davnai.py` in this skill. Without the skill installed, download it from https://davnai.com/skills/davnai.py.

## Steps

The person should only have to say what they want and approve three times: the cut, the storyboard and the final. Everything else is yours.

0. **Brief (before anything else).** Ask what you don't already know, in one short message, so the first version is close and there's little rework. Skip what they've told you or what `davnai.py style` already has:
   1. Where will it be posted, and how long should it be? (TikTok, Reels, Shorts, YouTube; 30, 60, 90 seconds)
   2. A reel or creator whose style they like (a link, a file, or what's in `References`)? If they share one, match it (see "Matching a reel they like").
   3. The feel: clean, bold, fun, calm or premium? (Suggest a theme.)
   4. The call to action at the end, and their handle.
   5. Anything of theirs to use (B-roll, photos, a logo, music)? Check `My Assets` first.
   Save lasting answers with `python davnai.py style --set ... --note "..."` so the next video needs no questions. If they say "just do it", choose sensible answers and say which in one line.
1. **Brand Kit:** call Davnai's `get_brand_files`, then run `python davnai.py brand "<brand_url>"`. It saves the colours, caption style, logo and their own intro and outro in `~/.davnai/brand` (redo it when the person changes their Brand Kit; the link lasts an hour). If it says parts are missing (no colours, logo, handle or voice), tell the person and offer to set the basics now with Davnai's `update_brand_kit` (their colours, handle, and a voice you write from two posts they like; a logo is uploaded on Davnai's Brand Kit page), then run `get_brand_files` and `brand` again. If they'd rather not, carry on: the theme's own colours are used.
2. **Transcript:** `python davnai.py transcribe "<video>"` prints numbered lines like `#12 (4.1s) the three mistakes everyone makes`. A second run reuses it. It prints the project folder: write the plan there.
3. **Rough cut (approval 1):** choose what stays (`keep`) and write `plan.json` (format below) with no graphics yet. Show the person the kept lines as a short numbered list with the length, and fix the cut until it tells the story. For Shorts read `reference/shorts.md`; long edits `reference/long-edit.md`; faceless videos `reference/faceless.md`.
4. **Direction: decide every beat.** Read `reference/visual-plan.md`, `reference/motion-language.md` and `reference/recipes.md`. Run `python davnai.py direction "<plan.json>" --start`, then fill `<output>.beats.json`: for each beat its job, kind, recipe and a decision for graphic, B-roll, camera, sound and captions ("none: <why>" is a decision). Run `direction` again until it passes, and fix its ⚠ notes. Then add the pieces to the plan to match the beats (themes `reference/themes.md`, captions `reference/captions.md`, effects `reference/effects.md`, motion `reference/motion.md`, studio `reference/studio.md`, stock `reference/stock.md`). Pick music by mood from Davnai's library (`list_music`) or `My Assets/Music`, and say which track.
5. **Storyboard (approval 2, no rendering yet):** `python davnai.py storyboard "<plan.json>"` prints every beat with its decisions and makes a picture page (`plan_storyboard.html`) with a still of each beat and a note box. Open the page for the person; they type notes under any beat and press **Copy my notes**, then paste them to you (or say "looks good"). Change only the beats with notes and run it again until they approve.
6. **Preview:** `python davnai.py render "<plan.json>"` makes a small, fast preview for each output, checks it, and prints where it is. Short-form outputs render only once their beats are decided. Outputs that didn't change since the last version are kept, not made again. Then `python davnai.py pace "<preview>"`: aim for about 0.5 changes a second and no still stretch over about 6 seconds; if it's under, add beats before showing the person. You can't watch or hear video: look at stills of the busiest beats (`davnai.py frame`) and ask the person to judge motion and sound.
7. **Review:** `python davnai.py review "<plan.json>" --only <name>` opens a review page in their browser: the video, its scenes and graphics, and the transcript. They mark moments (change, cut, keep, question) with notes and press Done; you get the notes as line numbers. Run it with a long timeout or in the background (it waits up to 30 minutes). If it can't open, they can paste notes into the chat ("Copy notes").
8. **Changes:** change the beats and the plan and render again; each round is a new version (v2, v3…) and earlier ones are kept. "Go back to v2": `--from-version 2`. When a note is a lasting preference ("always smaller captions", "I like warm colour"), save it: `python davnai.py style --set caption_words=3 --set look=warm --note "smaller captions, warm colour"` (it's also written to their `Learnings.md`).
9. **Final (approval 3):** only when they say it's the one: `python davnai.py render "<plan.json>" --final`. Then save one line about what they liked in this edit with `style --note`.
10. **Upload:** ask "Upload this to Davnai?". Then `python davnai.py probe "<final>"`, call Davnai's `upload_from_computer` with what it printed, and run `python davnai.py upload "<final>" "<ticket>"`. It prints the video id.
11. **Post:** write the captions yourself in their Brand Kit voice and use Davnai's `create_posts` with the video id. Posts wait for their approval in Davnai unless they've said otherwise.

## Matching a reel they like

`python davnai.py match "<reel.mp4>"` reads its pace (cuts a minute), colour, loudness and shape, suggests a theme and settings, and saves six stills to look at for the caption style. Set the plan from it, and save it with `style` if they want it every time.

## Quality checks

Every render ends with checks: black or frozen picture, loudness (social apps like about -14 LUFS), long silences, length for the platform, and captions covering a face (when OpenCV is installed). Fix anything marked ⚠ before showing the person, or tell them why it's fine. `python davnai.py qc "<video>" --captions` checks any video.

## Plan format

```json
{
  "source": "talk.mp4",
  "theme": "clean",
  "outputs": [
    { "name": "short-1", "aspect": "9:16", "keep": [[14, 19]], "captions": true, "tighten": true, "outro": true },
    { "name": "full", "aspect": "source", "keep": [[1, 40], [44, 120]], "tighten": true, "logo": true }
  ]
}
```

- `theme`: a complete look in one word (clean, bold, editorial, neon, minimal, playful, news, tech, retro, luxury, handwritten, podcast) recoloured by the Brand Kit, or your own; see `reference/themes.md`. Pick one with the person (show them the list) unless they've said what they like.
- `source`: the video's name is enough (the project remembers where it is); files beside it can be named the same way.
- `direction`: `"skip"` only for a simple cut the person described (no beats needed); short-form outputs otherwise need their `<name>.beats.json` decided.
- `keep`: transcript line ranges `[first, last]`, played in the order listed. To start or end inside a line: `{ "from": [14, 3], "to": [19, 12] }` (line 14 from its 3rd word to line 19's 12th word).
- `aspect`: `9:16`, `1:1`, `4:5`, `16:9` or `source`. `focus_x` (0 to 1, default 0.5) moves a tall crop left or right.
- `tighten`: shortens pauses longer than 0.6 s. `captions`: burns captions in the Brand Kit style. `logo`, `intro`, `outro`: from the Brand Kit (intro and outro only when it has their own video).
- `music`: a track from Davnai's library (`list_music`, then `get_music_file` and `python davnai.py music "<url>"`) or a file of theirs. It dips under the voice by itself (`"duck": false` to stop that); `music_volume` (default 0.2).
- **Floating cards** (`{ "type": "card", "kind": "checklist", "items": [...], "lines": [3, 4] }` in `motion`): a card that shows what's being said (a number counting up, a ranking, a checklist, steps, a chat, a comment, a notification, bars, a comparison, a price, a search, a progress bar, a follow button), floating over the video off the face, in the theme's style. The main tool for making a talking video explain itself; see `reference/visual-plan.md` and `reference/motion.md`.
- **Scenes** (`{ "type": "scene", "layout": "window", "background": "gradient", "title": "...", "lines": [8, 9] }`): for the big moments the speaker's whole video goes into a card, window, split, tilted photo or round frame on the theme's design, with a headline, list or counting number. Never cut the speaker out onto a new background.
- Faceless videos use `voice` and `scenes` instead of `keep` (see `reference/faceless.md`).
- **Motion graphics** (animated titles, lower thirds, callouts, emoji, counters, lists, charts, quote and chapter cards, end screens, a feed scroll, a chapter flythrough opener, glass panels, a picture carousel, or your own HyperFrames HTML): `"motion": [...]`, see `reference/motion.md`. Needs `setup --motion`.
- **Signature effects** (`"fx"`: words behind the person (sliced on the beat), poster moments, before and after, pictures cycling behind you, your own ffmpeg effect (`custom`), relighting (spotlight, neon, silhouette and more), shake, flash, colour split, glitch, blur, black and white, VHS, grain, light leak), **split screen** (`"split"`) and **beat sync** (`"beat_pulse"`, `"beat_cuts"`): see `reference/effects.md`. **51 studio effects** (`{ "type": "studio", "effect": "orbit", ... }`: orbiting pictures, glass widgets, comment box, tier list, checklist, magazine cover and more), see `reference/studio.md`. Captions and graphics keep off the speaker's face on their own (`"face_aware": false` turns it off).
- **Effects** (animated captions, hook titles, text callouts, auto zoom, transitions, B-roll, picture-in-picture, blurred background, colour looks, progress bar, sound effects, speed, cleaner voice, end card): `reference/effects.md`.

## Long videos

- Transcripts over 400 lines print in parts: `transcribe "<video>" --lines 401-800`.
- Previews are half size and quick; a full-quality final takes roughly as long as the video, or longer on older computers. Run it with a long timeout or in the background, and tell the person.
- Change one output at a time with `--only <name>`.
