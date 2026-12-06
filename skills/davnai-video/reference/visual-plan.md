# The visual plan: how to make an edit feel alive

Read this before planning any talking-head Short, Reel or TikTok. A clean cut with captions is not enough: people
scroll away from a video where nothing changes. The plan below is what separates a designed reel from footage with
words on it.

## 1. Beats before pieces: decide every beat

Read the transcript once (and note any word it misheard: "a phone" for "a fund", a name or handle) and split it into
**beats**: one whole idea each, usually one sentence (a long sentence can be two beats, but never cut a sentence so its
last word is a beat of its own). `python davnai.py direction "<plan.json>" --start` writes a first split by sentence in
`<output name>.beats.json` next to the plan; join or split them into ideas, then decide every beat before you choose
pieces:

```json
{ "summary": { "story": "Two people invest the same money; one pays up to $200,000 in tax, the other nothing.",
               "music": "a steady electronic track, quiet under the voice",
               "caption_fixes": [{ "heard": "into a phone", "say": "into a fund", "line": 4 }] },
  "beats": [
    { "lines": [4, 5], "job": "setup", "kind": "explain", "recipe": "number-count",
      "graphic": "stat card counting to $7,000, chip '8% a year · 30 years'", "broll": "none: the card carries it",
      "camera": "hold: the card is what moves", "sound": "pop on the landing", "captions": "on, '$7,000' in the accent",
      "see": "On \"$7,000\" a dark glass card slides up at the lower right, clear of the face, and a big glowing number counts up from 0 to $7,000 with \"every year\" under it. On \"8%\" a small tag pops in below: \"8% a year · 30 years\". The card stays until \"years\", then drops away as the next beat starts.",
      "text": ["$7,000", "every year", "8% a year · 30 years"],
      "why": "The viewer sees the money, the rate and the time before the comparison starts." } ] }
```

- **job**: hook, setup, proof, contrast, turn, payoff, ask or breather. A beat with no job gets cut or merged.
- **kind**: what the viewer sees:
  - `talk`: just the speaker (a breather; it makes the next visual hit harder);
  - `type`: a big word or headline (a title, a poster moment);
  - `explain`: a picture that makes the point land in one second with the sound off: a floating card, a scene, B-roll,
    a before and after.
- **recipe**: how the moment is built (`recipes.md`), or your own, described in `graphic`. These names are for you: the
  person never sees them.
- **graphic, broll, camera, sound, captions**: a decision each. "none", "hold" or "quiet" is a real decision when it
  says why ("none: the face carries this line"). Sound only for the moments that carry the story: a riser into a
  reveal, an impact on the biggest line, silence before a punchline.
- **see** (the heart of the storyboard, read by the person): what the viewer sees, in plain words, as if describing the
  finished video to someone who can't watch it: where on screen (top third, lower right, behind the person), how big,
  what colour, how it comes in and how it leaves, and on which word. At least 20 words for a type or explain beat, 8 for
  talk. Never the working words ("punch-and-breathe", "hold: the card is the movement").
- **text**: the exact words on screen, as a list ([] when there are none). The storyboard sketches them on the picture
  where `see` places them; `"place"` (top, middle, lower, behind, full) overrides that.
- **why**: one line on what the beat does for the viewer.
- **summary** (once, at the top of the file): the video in one sentence, the music and its mood, and every word the
  transcript misheard (`caption_fixes`), so the captions get fixed too.

`python davnai.py direction "<plan.json>"` checks it: every beat decided, every kept line in a beat, no number on
screen that isn't said, and the variety rules below. Short-form outputs don't render until it passes (a simple cut the
person described can say `"direction": "skip"`). Then put the pieces in the plan to match the beats.

Then read the beats as a whole:

- never the same kind three beats in a row;
- no look (recipe) more than twice, and words behind the person at most once, only when the person is small enough in the
  frame for the words to show;
- at least a quarter of the beats are `explain`;
- the strongest visual sits on the strongest line;
- neighbouring beats look different: layout, size, background, colour or direction of motion;
- numbers on screen are the numbers the person says. Never invent figures.

## 2. Pace targets (check them)

- Something changes on screen every **1 to 2 seconds** on a stressed word: a zoom, a scene, a graphic landing, a cut.
- Nothing sits still for more than about **3 seconds**.
- The first second is already interesting: open on a scene or a hook title, not a plain wide shot.

After a preview, run `python davnai.py pace "<preview.mp4>"`. It counts visual changes a second and the longest still
stretch. Aim for about 0.5 changes a second or more and no still stretch over about 6 seconds; if it's under, add beats
before showing the person. (A plain captioned talking head measures about 0.1 to 0.3.) (Graphics that move inside a scene count less than cuts and layout changes, so look at stills
of the busiest beats too.)

## 3. The tools for each kind

The speaker always stays in their own room: never cut them out onto a new background (the edges never look clean
enough). The design moves around them instead.

- **Floating cards** (`"type": "card"` in `motion`): the main tool for `explain` beats. A card shows the thing being
  said, over the video, off the face: it springs in, drifts gently while it's on, and leaves as the next one arrives.
  Pick the kind that makes the point land in one second with the sound off:

  | said | card `kind` |
  |---|---|
  | a number, an amount, a result | `stat` (counts up; `chip` for a small badge like "+8% a year") |
  | an item in a ranking or countdown | `rank` (`number`, `name`; `"of": 10` adds a bar that fills as the list goes on) |
  | things to consider, requirements, "you need..." | `checklist` (ticks one by one) |
  | how to do it, in order | `steps` |
  | something someone said or asked; a reaction | `chat` (bubbles in turn) or `comment` |
  | an event: a payment, a bill, a reminder, a message | `notification` (slides down from the top) |
  | amounts side by side | `bars` (grow; only real numbers) |
  | this vs that, good vs bad | `compare` (✓ and ✕) |
  | what something costs | `price` (a swinging tag) |
  | "people search for...", a question | `search` (types itself) |
  | a goal, a share, how far along | `progress` |
  | follow, subscribe, the ask | `follow` (the button gets tapped) |

  Each theme dresses cards its own way (paper and serif numbers for editorial, glowing dark glass for neon, thick
  outlines for playful, a code window for tech...). Vary the kind and the side (`"align": "left" | "right"`) between
  neighbouring cards; `"size": 0.75` for a smaller one.
- **Scenes** (`"type": "scene"`): the design takes over the frame and the speaker's whole video becomes part of it: a
  **card**, a small **window**, the lower half (**split**), a tilted photo (**tilt**) or a round frame on the face
  (**circle**, **bubble**), over a designed background, with a headline, a list or a counting number. Use them for the
  big moments (the hook, a turn, the payoff), not every beat.
- **The speaker small or gone**: the design decides how big the speaker is. When the picture matters more than the
  face (a product, a place, a result, an app), shrink them (`window`, `bubble`) or cut away to full-screen B-roll for a
  moment. When the face matters (an emotion, a joke, a promise), give it the whole frame.
- **Zooms**: a punch (`"style": "punch"`) on stressed words and turns; a slow push (`"smooth"`) under a build-up. Vary
  the sizes (1.08 to 1.25).
- **Type**: titles and poster moments. Words behind the speaker only when the words sit well clear of the head.
- **Studio effects**: orbiting pictures, glass widgets, tier list and more.
- **B-roll** (`"broll"`): when the person names something people can see (a place, a product, a car, an app, a
  result), cut to it: their own clips and photos first, then free stock (`reference/stock.md`). `"mode": "full"` for a
  cutaway (keep it under 2 seconds so we come back to the speaker), `"pip"` for a picture-in-picture beside them,
  `"sticker"` for a small picture or logo they own. Never use another company's logo as decoration; a brand name as text
  is fine.
- **Lists and countdowns**: one card per item on its own line (`rank` with `"of"`), moving between left, right and
  centre, and the biggest card for the last item.

One theme per video: every card, scene, title and caption comes from it. Don't mix styles in one frame.

## 3b. Make each video look like itself

Two videos must not look like the same template with different colours. The theme dresses the cards and draws scenes
its own way, and has its own favourite scene layouts:

| theme | feel | scene layouts it's made for |
|---|---|---|
| editorial | a magazine: paper, serif headlines with an italic word, page numbers, photos in white borders | tilt, circle, card |
| neon | a dark club: glowing type and outlines, light streaks, flicker | bubble, window, tilt |
| playful | stickers: candy colours, outlines, bouncing | tilt, bubble, card |
| news | a broadcast: hard wipes, red bars, a ticker | split, window, card |
| tech | a developer's screen: app windows, mono type, typed words | window, split, card |
| retro | the 80s: sunset stripes, slides | tilt, card, circle |
| luxury | black and gold: thin lines, wide tracking, slow | card, circle |
| handwritten | a notebook: marker type, scribbled arrows | tilt, card, bubble |
| podcast | a studio: round frames, sound bars | circle, bubble, split |
| clean, minimal, bold | friendly / quiet / loud | card, window, split |

Run `python davnai.py style` first: it lists the themes and layouts of the person's last videos. Pick a different theme
and a different mix unless they've chosen a fixed theme.

Before showing anything, look at a still of every card and scene at full size: no word cut off, nothing on the face,
nothing under the top 12% or bottom 23% of a tall frame (the apps draw there).

## 4. Captions

Captions run the whole way through. While an effect fills the frame they move up out of its way. While a scene shrinks the
speaker, they drop to the bottom of the frame, clear of the scene's headline. Highlight the words that matter
(`emphasis`), 2 to 4 words at a time, placed where they don't cover the face (`caption_y`).

## 5. Sound

- Every punch zoom and effect gets a whoosh or hit automatically, thinned so sounds never crowd; scenes whoosh in and cards pop in.
  Override one with `"sound": "<name>"` or turn it off with `"sound": false`.
- Music sits under the voice and dips while they speak (`"music"`; from Davnai's library or their own file). It fades
  in and out by itself. Pick its mood from the topic and tell the person which track you chose.
- The voice is cleaned and evened out automatically (`"voice": "raw"` turns it off).

## 6. Matching a reference

When the person shares a reel they like, look at it properly before planning: stills across the whole video
(`python davnai.py match "<reel>"`) and its pace (`python davnai.py pace "<reel>"`). Write down the backgrounds,
type, caption style, layouts, graphics, transitions and cut rate. Your edit's pace numbers should be within about 20% of
the reference's before you show the person.

## 7. Example (a 60-second finance tip)

| beat | said | job | kind | on screen |
|---|---|---|---|---|
| 1 | "If you understand compounding..." | hook | explain | window scene: "Tax-free compounding", slow push |
| 2 | "Let me show you why." | turn | talk | punch zoom |
| 3 | "$7,000 a year at 8% for 30 years" | setup | explain | `stat` card counting to $7,000, chip "8% a year · 30 years" |
| 4 | "two Canadians..." | setup | explain | `compare` card: "TFSA" vs "Non-registered" |
| 5 | "about $800,000" | proof | explain | `stat` card counting to $800,000 on the right, impact |
| 6 | "That's incredible." | payoff | talk | punch zoom, full face |
| 7 | "...pay capital gains tax" | contrast | explain | `notification`: "Tax bill: $120,000-$200,000" |
| 8 | "max out your registered accounts" | payoff | explain | `checklist` card: TFSA, RRSP |
| 9 | "Follow for more" | ask | explain | `follow` card, the button gets tapped |
