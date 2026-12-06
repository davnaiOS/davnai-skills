# Motion graphics (HyperFrames)

Animated graphics drawn in the person's Brand Kit (colours, caption font, logo), placed by transcript lines. They're made with [HyperFrames](https://github.com/heygen-com/hyperframes) (open source, Apache 2.0) on this computer, installed by `python davnai.py setup` with everything else. Only the moments with graphics are rendered by HyperFrames, so long videos stay quick.

Which graphic suits which line is in `recipes.md`; how every graphic moves (land on the word, act, hold, hand off) is in `motion-language.md`. Decide the beats first (`visual-plan.md`).

Add `"motion": [ ... ]` to an output. Each graphic has a `type` and either `"lines": [first, last]` (shown while those lines are spoken), `"at": "start"` or `"at": "end"` with `"seconds"`. Optional: `"position"` (top, upper, middle, lower, bottom; corners for callouts), `"hold"` (seconds it stays after the lines, default 0.3).

| type | fields | what it does |
|---|---|---|
| `title` | `text`, `style`: pop, slide, bounce, words, typewriter, glow | Big animated headline in a brand-colour box. |
| `lower_third` | `name`, `role` | Name and role slide in with an accent bar. |
| `callout` | `text`, `emoji` (optional), `position` (top-left, top-right, middle, bottom-left, bottom-right) | Bubble pops in and wiggles. |
| `emoji` | `emoji`, `position` | Big emoji pops in and wiggles. |
| `counter` | `from`, `to`, `prefix`, `suffix`, `label`, `decimals` | Number counts up ("0 → 10,000+ followers"). |
| `list` | `title`, `items` | Steps or points tick in one by one. |
| `chart` | `title`, `bars`: [{ `label`, `value`, `display` }] | Bars grow in. |
| `quote` | `text`, `author` | Full-screen quote card in the brand colour. |
| `chapter` | `number`, `text`, `seconds` (default 2.2) | Full-screen chapter card that wipes in and out. |
| `end_screen` | `text`, `handle`, `button` | Logo, text, handle and a pulsing button (`"at": "end"`). |
| `feed` | `caption`, `likes`, `handle` (Brand Kit handle by default) | Your video plays inside a social post that scrolls up a phone feed into place, gets a like, then zooms back to full screen. 3 to 5 seconds works best. |
| `scene` | `layout` (`card`, `window`, `split`, `tilt`: the whole video in a frame; `circle`, `bubble`: the face in a round frame; `full`). The speaker is never cut out onto a new background, `background` (`grid`, `gradient`, `dark`, `light`, `dots`, a colour code, or a picture file), `kicker`, `title`, `highlight` (words in the accent), `items` (a list), `number` (`{ "to": 800000, "prefix": "$", "label": "after 30 years" }`), `sub` | Drawn in the theme's own style (see `reference/visual-plan.md` for each theme's layouts). The text animates in, then the video goes back to full screen. Captions drop to the bottom of the frame while the scene is on. 1.5 to 5 seconds. Neighbouring scenes should differ in layout or background. |
| `card` | `kind` and its fields (below), `align` (`left`, `right`, centre by default), `size` (0.6 to 1.2), `position` | A floating card that shows what's being said, over the video and off the face: it springs in, drifts gently, and leaves as the next card arrives. Drawn in the theme's own style. |
| `glass` | `title`, `text`, `items`, `icon` | A frosted-glass card (the video shows through, blurred) with a light sheen. Kept off the face and the captions. |
| `carousel` | `images` (3 or more), `turns` (default 0.5) | Pictures on a slowly turning 3D ring over the video. |
| `flythrough` | `chapters`: `[{ "text": "The setup", "line": 4 }, ...]`, `title` (default "Coming up") | A "coming up" opener: a card per chapter (a still from that line and its title) flies past in 3D. Use `"at": "start"`; it lasts about 1 s per chapter. Great for long videos. |
| `block` | `name` (catalog) or `html` (your copy), `vars`, `fit` | A whole catalog scene (see below). |
| `custom` | `html`: a file you write | Anything else (see below). |

```json
"motion": [
  { "type": "title", "text": "3 mistakes nobody tells you", "style": "words", "at": "start", "seconds": 2.5 },
  { "type": "lower_third", "name": "Ada Obi", "role": "Founder, Studio Ada", "lines": [2, 3] },
  { "type": "counter", "from": 0, "to": 10000, "suffix": "+", "label": "followers", "lines": [9, 9] },
  { "type": "list", "title": "3 steps", "items": ["Plan", "Film", "Post"], "lines": [14, 18] },
  { "type": "end_screen", "text": "Follow for more", "at": "end", "seconds": 3 }
]
```

Good taste: one graphic at a time; keep them off faces (use `position`); titles under 7 words; let a graphic stay at least 1.5 s.

## Your own graphic (`custom`)

Write an HTML fragment (no `<html>` or `<body>`) with its elements and a script that registers its animation. Size things from `BRAND.width`/`BRAND.height`; colours from `BRAND.primary`, `BRAND.secondary`, `BRAND.accent`; font `BRAND.font`. Animate only through the GSAP timeline you're given (no timers or CSS transitions), so every frame renders the same.

```html
<div class="burst" style="position:absolute;left:10%;top:20%;font-size:120px">💥</div>
<script>
registerDavnai(function (tl, root, start, duration, BRAND) {
  tl.from(root.querySelector(".burst"), { scale: 0, rotation: -90, duration: 0.5, ease: "back.out(3)" }, start);
  tl.to(root.querySelector(".burst"), { autoAlpha: 0, duration: 0.3 }, start + duration - 0.3);
});
</script>
```

Then: `{ "type": "custom", "html": "motion/burst.html", "lines": [12, 12] }`.

## Floating cards (`card`)

One card at a time, on the line where the thing is said. Fields by `kind`:

| kind | fields | example |
|---|---|---|
| `stat` | `value`, `prefix`, `suffix`, `decimals`, `label`, `chip`, `title` | `{ "type": "card", "kind": "stat", "value": 7000, "prefix": "$", "label": "every year", "chip": "+8% a year", "lines": [5, 5] }` |
| `rank` | `number`, `name`, `sub`, `of` (the list's length: a bar fills as it goes) | `{ "type": "card", "kind": "rank", "number": 10, "of": 10, "name": "Subaru", "lines": [5, 5], "align": "left", "size": 0.75 }` |
| `checklist` | `title`, `items` (up to 6) | `{ "type": "card", "kind": "checklist", "title": "Before you buy", "items": ["Price", "Insurance", "Maintenance"], "lines": [1, 2] }` |
| `steps` | `title`, `items` | numbered, in order |
| `chat` | `name`, `messages`: `[{ "from": "them", "text": "..." }, { "from": "me", "text": "..." }]` | bubbles appear in turn |
| `comment` | `name`, `text`, `likes` | a viewer's comment; the heart fills |
| `notification` | `app`, `icon`, `title`, `text`, `time` | slides down from the top |
| `bars` | `title`, `bars`: `[{ "label": "...", "value": 1500, "text": "$1.5K", "highlight": true }]`, `prefix`, `suffix` | real numbers only |
| `compare` | `title`, `left` / `right`: `{ "label", "value", "note", "good": true/false }` | VS between them, ✓ and ✕ |
| `price` | `item`, `price`, `note` | a tag that swings in |
| `search` | `text`, `results` (grey result lines, default 2) | the words type themselves |
| `progress` | `label`, `value`, `of` (default 100), `suffix` | a bar fills, the number counts |
| `follow` | `name`, `text`, `button`, `done` | the button gets tapped and turns to "Following ✓" |

Cards pop in with a sound (`"sound": false` to turn it off). Never invent numbers: a card shows what the person says.

## Catalog scenes (`block`)

HyperFrames' catalog has 448 ready-made pieces (transitions, caption styles, lower thirds, effects, charts, 3D, phone screens, follow buttons...). `python davnai.py catalog <words>` searches it (`--type block` for whole scenes).

- A whole scene goes straight in: `{ "type": "block", "name": "tiktok-follow", "at": "end", "seconds": 3 }`. It's fitted to the video (`"fit": "cover"` to fill it) and can take `"vars"` if the scene declares variables.
- Catalog scenes come with sample names, pictures and logos. Before using one, run `python davnai.py catalog-get <name>`, copy the file next to the plan, replace the samples with the person's own (handle, photo, brand colours) and use `{ "type": "block", "html": "motion/tiktok-follow.html", ... }`. Never show another company's name or logo as if it were the person's, and don't make a video look like an official post from an app.
- Components (single effects) come the same way: adapt one into a `custom` graphic below.

HyperFrames also has a large catalog of ready-made pieces (captions, transitions, lower thirds, charts, 3D, backgrounds): `node ~/.davnai/motion/node_modules/hyperframes/bin/hyperframes.mjs catalog <words>` to search, `add <name>` to get one; adapt it into a `custom` fragment with the person's brand colours.
