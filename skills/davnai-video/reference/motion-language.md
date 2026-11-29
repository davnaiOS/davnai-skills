# Motion language: how things move

Read this before writing the beats. It is the craft every graphic, zoom and sound follows, whatever the theme. A
theme decides how things look; this decides how they behave.

## 1. Every graphic is an action, not an appearance

A graphic that just fades in and sits there reads as a template. Each one acts out the line being said, in phases:

| phase | what happens | starting length |
|---|---|---|
| approach | it travels in from a direction that means something (a notification from the top, a reply from the side, a stamp from above) | 0.10–0.20 s |
| land | it arrives on the spoken word, with a small settle (a 2–6% overshoot), not a long float | 0.06–0.14 s |
| inner action | the thing does its job: the number counts, the tick lands, the words type, the line draws | as long as the words take |
| hold | it stays complete and readable while the thought is spoken | 0.5–1.5 s after the inner action |
| exit or handoff | it leaves in 0.15–0.30 s, or turns into the next graphic (shrinks to a corner, slides aside) instead of vanishing | 0.15–0.30 s |

Most of the travel happens in the first few frames: arrivals use `power3.out` or `expo.out`; small objects that land
(cards, stamps, stickers) may use `back.out(1.4–1.8)`. Exits use `power2.in`. Data (numbers, bars, charts) never
bounces: it eases and stops exactly.

## 2. Timing comes from the words

- A graphic lands on its **spoken trigger**: the first word that carries the idea (the number, the name, the verb of
  the claim), not the start of the sentence. In the plan, land it on that transcript line; the script times it.
- Readable hold: about 0.3 s plus 0.25 s per word on screen. Six words need about 1.8 s visible after they land.
- Lists reveal item by item as each item is said, never all at once (a recap of everything already said is the one
  exception).
- One graphic at a time. When the next one is due, the current one hands off or leaves first.

## 3. Density and breathing

- Fast passages (a list, a build-up): a change every 1–2 s, overlapping the exit of one with the approach of the next.
- After a big hit (the payoff, the reveal), give 1–2 s of plain speaker. The breather makes the next hit land.
- Never the same kind of beat three times in a row; neighbouring graphics differ in side, size or direction.
- The first second already moves: a hook title, a scene or a card, never a plain wide shot.

## 4. Camera

- The camera moves for its own reason, separate from the graphics: a punch-in (1.08–1.25) on a stressed word or a
  turn, a slow push (over 2–4 s) under a build-up, a return to the wide shot after a hit.
- Don't zoom and land a big graphic on the same frame unless the moment is the biggest of the video.
- A zoom of a screen or app is not a camera move: move the screen inside its own frame.

## 5. Sound

- Each landing gets one short sound with a sharp start (pop, click, tick, hit); a reveal may get a riser that ends
  exactly on the landing.
- Never two cues within 0.4 s; a quiet video beats a cluttered one.
- Silence just before a punchline is a sound decision too.
- Music sits under the voice and dips while the person talks. Pick its mood from the topic.

## 6. Type and captions

- Captions: 2–4 words at a time, the whole phrase at once (not word by word), at chest height on a tall video, key
  words in the accent. They move out of the way of a graphic, never under it.
- On-screen words are short: titles under 7 words, card labels 1–3 words. Never a sentence the viewer has to read
  while listening to a different one.
- Numbers on screen are exactly the numbers the person says.

## 7. Space

- Off the face, clear of the top 12% and bottom 23% of a tall frame (the apps draw there).
- The speaker stays in their own room. Graphics move around them; they are never cut out onto a new background.
- When the picture matters more than the face (a product, an app, a place), make the speaker small (window, bubble)
  or cut away for under 2 seconds.

## 8. Writing your own graphic (`custom`)

When a recipe needs more than a built-in card, write a `custom` HTML fragment (see `motion.md`). Rules that keep it
rendering the same every time:

- Animate only through the timeline you're given (`tl`), with `tl.fromTo(...)` for anything that starts hidden or
  part-visible (a `from()` with a partial opacity doesn't seek correctly).
- Give your class names a short prefix of their own (`st-`, `pr-`, `an-`...): plain names like `.row` or `.card`
  clash with the page.
- Size from `BRAND.width` and `BRAND.height`, colours from `BRAND.primary`, `BRAND.accent` and `BRAND.secondary`, the
  font from `BRAND.font`. No timers, CSS transitions or random numbers.
- Look at a still of it at full size before showing the person (`davnai.py frame` on the preview).
