# Recipes: graphics that act out the line

A recipe is a way of building a moment, not a fixed look. Pick the one that makes the line land in one second with
the sound off, then adapt it: the person's words, the theme, the side of the frame, the timing of their speech. Write
the recipe's name in the beat (`"recipe": "number-count"`) and build it with the plan piece named under **Build**.
Follow `motion-language.md` for how it moves. Invent a new recipe when none fits; say what it does in the beat.

Each recipe lists the **trigger** (what in the speech calls for it), how to **build** it, its **timing**, ways to
**vary** it so two videos never look the same, and what to **avoid**.

## Words and numbers

### phrase-catch
The spoken phrase itself becomes the graphic.
- **Trigger:** a short claim or hook ("Stop doing this", "Nobody tells you this").
- **Build:** `title` with `"style": "words"` or `"pop"`, 2–6 words; a scene's `title` for a bigger moment.
- **Timing:** lands on the first stressed word; holds through the phrase; hands off to the next beat or shrinks away.
- **Vary:** which word takes the accent colour (`highlight`), top or upper position, theme type.
- **Avoid:** whole sentences; repeating the caption word for word on the same frame (drop captions for that beat).

### number-count
A number that counts up to what the person says.
- **Trigger:** an amount, result or count ("$800,000", "10,000 followers", "3 years").
- **Build:** `card` `stat` (`chip` for the context, like "8% a year"); a scene's `number` for the payoff.
- **Timing:** the count ends exactly as the number is said; an impact sound on the end.
- **Vary:** left or right, card size, chip wording.
- **Avoid:** numbers the person didn't say; counting slowly past the spoken word.

### price-tag
- **Trigger:** what something costs. **Build:** `card` `price`. **Timing:** swings in on the price, settles, holds.
- **Avoid:** a price with no item name.

### progress-goal
- **Trigger:** a share, a goal or how far along ("halfway there", "80% of people"). **Build:** `card` `progress`.
- **Timing:** the bar fills while the number is said; no bounce.

## Comparisons and order

### versus
Two options face each other.
- **Trigger:** this vs that, good vs bad, old way vs new way.
- **Build:** `card` `compare` (✓ and ✕); a `split` scene for the main contrast of the video.
- **Timing:** the first side lands when it's named, the second when it's named; the winner gets the accent.
- **Avoid:** colour as the only cue; keep the ✓ / ✕ and the labels.

### ranking
A countdown or top list.
- **Trigger:** "number 5…", "the best…", a ranked list.
- **Build:** one `card` `rank` per item with `"of"` (the bar fills as the list goes on), on the item's own line.
- **Timing:** each card lands on the item's name and leaves as the next one comes.
- **Vary:** alternate left, right and centre; the last item gets the biggest card or a scene.

### checklist-tick
- **Trigger:** things to consider, requirements, "you need…". **Build:** `card` `checklist`.
- **Timing:** each tick lands as its item is said. Up to 6 items; split longer lists over two beats.

### steps-path
- **Trigger:** how to do it, in order. **Build:** `card` `steps`. **Timing:** the current step lights as it's said.

### bars-compare
- **Trigger:** amounts side by side, real figures only. **Build:** `card` `bars` (`highlight` the one that matters).
- **Timing:** bars grow one after another as each is said. **Avoid:** made-up or rounded-beyond-recognition values.

## Screens and messages

### notification-drop
- **Trigger:** an event: a payment, a bill, a reminder, a message, "then I got an email".
- **Build:** `card` `notification` (app name, title, text). Two or three in a row stack: write a `custom` stack
  (each new one pushes the last down).
- **Timing:** slides down from the top on the trigger word; a short tick sound.
- **Avoid:** real company logos as decoration; an official-looking app screen.

### chat-thread
- **Trigger:** something someone said or asked, a reaction, a DM. **Build:** `card` `chat` (bubbles in turn) or
  `comment` for one viewer comment.
- **Timing:** each bubble appears as its words are said.

### search-type
- **Trigger:** "people search for…", a question everyone asks. **Build:** `card` `search` (the words type themselves).

### prompt-send
A prompt box types the request, the send button is pressed, the answer appears.
- **Trigger:** "I asked ChatGPT/Claude…", any instruction to a tool.
- **Build:** `custom` (below). Generic box; never draw a real app's logo or exact interface.
- **Timing:** typing matches the spoken words; the press lands on "and it said…"; the answer fades in line by line.

```html
<div class="pr-box"><div class="pr-text"></div><div class="pr-send">➤</div></div>
<div class="pr-answer">Here are three ideas…</div>
<style>
.pr-box{position:absolute;left:8%;right:8%;top:30%;padding:3.2% 4%;border-radius:28px;background:#fff;color:#111;display:flex;align-items:center;gap:3%;box-shadow:0 12px 40px rgba(0,0,0,.25)}
.pr-text{flex:1;min-height:1.2em}.pr-send{width:1.8em;height:1.8em;border-radius:50%;display:grid;place-items:center;color:#fff}
.pr-answer{position:absolute;left:8%;right:8%;top:44%;padding:3% 4%;border-radius:24px;background:rgba(255,255,255,.92);color:#111}
</style>
<script>
registerDavnai(function (tl, root, start, duration, BRAND) {
  var box = root.querySelector(".pr-box"), text = root.querySelector(".pr-text"), send = root.querySelector(".pr-send"), ans = root.querySelector(".pr-answer");
  var words = "Write me three hooks about saving money".split(" ");
  root.style.fontFamily = BRAND.font; box.style.fontSize = ans.style.fontSize = (BRAND.width * 0.042) + "px"; send.style.background = BRAND.primary;
  tl.fromTo(box, { y: BRAND.height * 0.04, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.18, ease: "power3.out" }, start);
  text.innerHTML = words.map(function (w) { return "<span>" + w + " </span>"; }).join("");
  text.querySelectorAll("span").forEach(function (sp, i) { tl.fromTo(sp, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.01 }, start + 0.2 + i * 0.12); });
  var press = start + 0.3 + words.length * 0.12;
  tl.fromTo(send, { scale: 1 }, { scale: 0.82, duration: 0.08, yoyo: true, repeat: 1 }, press);
  tl.fromTo(ans, { y: 20, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.25, ease: "power3.out" }, press + 0.2);
  tl.to([box, ans], { autoAlpha: 0, duration: 0.2, ease: "power2.in" }, start + duration - 0.2);
});
</script>
```
(Set the words from the transcript. Each word is its own span revealed on the timeline, so any frame renders the same; callbacks like `tl.call` don't fire when the renderer jumps to a frame.)

## Emphasis and verdicts

### verdict-stamp
A stamp slams onto the frame: TRUE, MYTH, AVOID, WORTH IT.
- **Trigger:** a judgement ("that's a myth", "never do this", "worth every penny").
- **Build:** `custom`: a bordered word, rotated −8 to −12°, starting at 1.6× scale and transparent, landing at 1× in
  0.12 s with `back.out(2)`; a short `shake` effect and an `impact` sound on the landing.
- **Timing:** lands on the verdict word; holds 1 s; fades.
- **Avoid:** more than one stamp in a video; red as the only signal (the word carries it).

### drawn-annotation
A circle, underline or arrow draws itself onto the thing being talked about.
- **Trigger:** "look at this", "right here", pointing at something on screen, a word in a title.
- **Build:** `custom` SVG path with `stroke-dasharray` equal to its length, animated with
  `tl.fromTo(path, {strokeDashoffset: len}, {strokeDashoffset: 0, duration: 0.35, ease: "power2.inOut"}, start)`;
  stroke in the accent, a slightly uneven hand-drawn path.
- **Timing:** draws on the pointing word; stays while it's discussed.
- **Avoid:** drawing over the face.

### punch-and-breathe
Not a graphic: the camera does the work.
- **Trigger:** a stressed word, a turn ("but here's the thing"), a joke.
- **Build:** `zoom` punch (1.1–1.25) on the word; the next beat is plain speaker at full frame.
- **Avoid:** zooming every line; the same zoom size twice in a row.

### quote-pull
- **Trigger:** a line worth quoting, someone else's words. **Build:** `quote`, or a scene with the quote as `title`.
- **Timing:** words arrive in time with the speech; holds after.

## Showing the real thing

### cutaway-proof
- **Trigger:** the person names something people can see: a place, a product, a car, an app, a result.
- **Build:** `broll` `"mode": "full"` under 2 s, then back to the speaker. Their own clips first, then free stock.
- **Avoid:** stock that doesn't match the words; logos of other companies as decoration.

### speaker-window
The picture matters more than the face for a moment.
- **Trigger:** showing a product, screen, chart or place while still talking about it.
- **Build:** a `window` or `bubble` scene (the speaker small) with the picture or headline taking the frame; or `broll`
  `"mode": "pip"`.
- **Timing:** 1.5–5 s, then back to full frame.

### before-after
- **Trigger:** a transformation, a result vs where they started.
- **Build:** their two pictures in a `custom` slider (a divider sweeps across); `card` `compare` for words only.

## Openers, turns and endings

### hook-open
- **Trigger:** the first line. **Build:** a scene (`window`, `card` or `split`) with the hook as `title`, or
  `phrase-catch` with a punch-in. The first frame already moves.

### chapter-turn
- **Trigger:** a new section or topic turn ("Part two", "now the important bit").
- **Build:** `chapter` card, or a short `title` with a whoosh; long videos can open with a `flythrough`.

### follow-ask
- **Trigger:** "follow for more", "subscribe", the call to action.
- **Build:** `card` `follow` (the button gets tapped) or `end_screen` with their handle.
- **Avoid:** asking for the follow before the payoff.
