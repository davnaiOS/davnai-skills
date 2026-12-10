# Promo from a website (no recording needed)

A 15 to 30 second promo made from one web page: their product page, their homepage, an event or a launch. It's a
faceless video (`faceless.md`) built from the page's pictures and words, with motion graphics (`motion.md`) and a
voice-over or music. Use it for **their own** site or one they have the right to promote.

1. **Read the page:** `python davnai.py site "<address>"`. It saves the page's words, prices, pictures and logo in a
   project (`<site> promo.davnai`, with `site.json` and a `site` folder of pictures) and prints a summary. If the
   pictures are poor, use their own (`My Assets`), stock (`stock.md`) or graphics only.
2. **Script first (approval 1):** write a script the person approves before anything is made:
   - **Hook** (first 2 seconds): the problem or the promise, under 8 words (`davnai-hooks` has formulas).
   - **Three points**, each one short line, taken from the page (never invented). Prices only exactly as the page says them.
   - **Call to action** with the address ("Start free at davnai.com").
   - 15 s ≈ 40 words, 30 s ≈ 75 words. Show it, with the pictures you'd use for each line, and wait for their OK.
3. **Voice or music:** their own recording, a free voice made here (`python davnai.py voice script.txt -o voiceover.wav`;
   tell them it's an AI voice), or music only with the words on screen. Transcribe the voice-over
   (`python davnai.py transcribe "voiceover.wav"`).
4. **Plan** (`faceless.md`): one scene per line using `site/…` pictures (a new picture every 2 to 4 seconds), the Brand
   Kit theme (or the site's colour from `site.json`), and motion graphics that act out the words: a `title` for the
   hook, `list` or `card` for the points, `counter` for a number the page states, the logo, and an `end_screen` with
   the address and a button. Captions on. 9:16 for Reels, Shorts and TikTok; 1:1 or 16:9 if they ask.
5. Then as usual: `direction`, the **storyboard** (approval 2), a preview, and the **final** (approval 3). Upload and
   post through Davnai if they want.

Rules: use only what the page says (no made-up numbers, reviews or claims); keep their brand's name exactly as written;
don't use another company's site, logo or pictures to promote something else.
