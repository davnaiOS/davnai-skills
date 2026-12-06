# Styles: ready-made looks for every video

Pick one with the person in the brief ("Which style: Bold coach, Calm explainer, Money and numbers…?"), or
suggest the one that fits the topic. Put it in the plan as `"style": "<key>"` (for the whole plan or one
output). It sets the plan's look (theme, colour, captions, cuts) underneath your own choices: anything the plan
or the person's saved preferences say wins. Then plan the beats to match it: `direction` warns when the mix of
beats is far from the style, and the storyboard says which style it follows. Save a favourite with
`python davnai.py style --set style=<key>`. A reel the person brings (`match`) always wins over a style.

## Bold coach (`bold-coach`)

For business, sales, motivation and personal-brand advice. Fast and confident: big two-word captions, a hard hook in the first second, punch-ins on the key words, a hit on every big line.

- **Graphics:** titles on the boldest claims, stat cards for every number, checklists and comparisons, one poster moment on the biggest line.
- **B-roll:** rare: only when a thing is named.
- **Camera:** a punch-in on a stressed word every few seconds.
- **Sound:** a hit on the big lines, a riser before the payoff, silence before the punchline.
- **Music:** driving and upbeat, low under the voice.
- **Opens with** the boldest claim as a big title in the first second. **Ends with** a direct ask with a follow card.
- **Beats:** about 30% explain, 25% type, at most 35% plain talk.
- **Sets:** `theme: "bold"`, `look: "punchy"`, `transition: "flash"`, `auto_zoom: true`, `tighten: true`, `caption_words: 2`, `caption_animation: "pop"`, `progress_bar: true`

## Calm explainer (`calm-explainer`)

For teaching, how-tos, health, education and anything that needs trust. Unhurried and clear: clean captions, one card per point, soft cuts, room to breathe between ideas.

- **Graphics:** one floating card per point (steps, checklist, a single number), a lower third with the name early on.
- **B-roll:** now and then, to show what's explained.
- **Camera:** slow pushes, no jumps.
- **Sound:** quiet: a soft pop when a card lands, nothing else.
- **Music:** calm and warm, very low.
- **Opens with** the question the viewer has, said plainly, with a short title. **Ends with** a one-line summary card, then a gentle ask.
- **Beats:** about 35% explain, 10% type, at most 50% plain talk.
- **Sets:** `theme: "clean"`, `look: "soft"`, `transition: "dissolve"`, `auto_zoom: false`, `tighten: true`, `caption_words: 4`, `caption_animation: "fade"`

## Money and numbers (`money-numbers`)

For finance, investing, business results and anything with figures. Clear and credible: every figure on screen as it's said, comparisons side by side, charts that grow, clean colour.

- **Graphics:** counting stat cards, compare cards (before and after, this or that), bars, price tags, a checklist to sum up.
- **B-roll:** rare: a chart or screen when a product or account is named.
- **Camera:** a slow push while a number counts, a punch-in on the result.
- **Sound:** a tick as numbers count, an impact on the final figure.
- **Music:** steady and modern, low.
- **Opens with** the most surprising number, counting up in the first two seconds. **Ends with** the key takeaway as a card, then the ask.
- **Beats:** about 45% explain, 15% type, at most 35% plain talk.
- **Sets:** `theme: "editorial"`, `look: "cinematic"`, `transition: "fade"`, `auto_zoom: true`, `tighten: true`, `caption_words: 3`, `caption_animation: "pop"`

## Countdown or list (`countdown`)

For top 10s, rankings, tips and "X things" videos. A list you can follow: a numbered card for each item, a bar that fills as it goes, a quick reveal on every item.

- **Graphics:** a rank card for every item (number and name, a bar that fills), a title for the list at the start, the winner as a poster moment.
- **B-roll:** a picture of each item when it's a thing (a car, a place, a product).
- **Camera:** a punch-in as each number lands.
- **Sound:** a whoosh between items, a hit on number one.
- **Music:** energetic, steady beat.
- **Opens with** the list's promise as a title, and a glimpse of number one. **Ends with** a recap of the list, then the ask.
- **Beats:** about 45% explain, 20% type, at most 30% plain talk.
- **Sets:** `theme: "news"`, `look: "vivid"`, `transition: "whip"`, `auto_zoom: true`, `tighten: true`, `caption_words: 3`, `caption_animation: "bounce"`, `progress_bar: true`

## Podcast clip (`podcast-clip`)

For interviews, podcasts, panels and long conversations cut into clips. The conversation is the show: the whole wide shot on a blurred background, big centred captions, the key words lit up.

- **Graphics:** a lower third for each speaker, a quote card on the best line, little else.
- **B-roll:** none: the faces carry it.
- **Camera:** gentle zooms on whoever speaks, a punch-in on the best line.
- **Sound:** clean voices; no effects.
- **Music:** none, or very soft at the start and end.
- **Opens with** the strongest line of the conversation first, as a quote. **Ends with** who they are and where to hear the rest.
- **Beats:** about 15% explain, 15% type, at most 70% plain talk.
- **Sets:** `theme: "podcast"`, `look: "warm"`, `transition: "dissolve"`, `auto_zoom: true`, `tighten: true`, `caption_words: 3`, `caption_animation: "pop"`, `fill: "blur"`, `clean_audio: true`

## Story-time (`story-time`)

For personal stories, lessons learned and behind the scenes. Close and personal: few graphics, close-ups on the emotional lines, music that rises with the story.

- **Graphics:** a chapter title when the story turns, one poster moment at the peak, nothing else.
- **B-roll:** photos or clips from the story when they exist.
- **Camera:** slow pushes into the emotional lines.
- **Sound:** silence before the turn, the music swells at the peak.
- **Music:** cinematic, builds with the story.
- **Opens with** the moment it all changed, said first. **Ends with** the lesson in one line, held on screen.
- **Beats:** about 15% explain, 15% type, at most 65% plain talk.
- **Sets:** `theme: "minimal"`, `look: "cinematic"`, `transition: "dissolve"`, `auto_zoom: true`, `tighten: false`, `caption_words: 4`, `caption_animation: "type"`

## Product or demo (`product-demo`)

For products, apps, tools, unboxings and tutorials with something to show. Show, don't tell: the thing on screen as it's named, short text labels, clean cuts.

- **Graphics:** short labels on what's shown, a price tag, a checklist of features, a search or notification card for apps.
- **B-roll:** often: the product, screens and close-ups whenever they're named.
- **Camera:** a punch-in on details.
- **Sound:** a click or pop on each label.
- **Music:** light and modern.
- **Opens with** the result first (what it does), then how. **Ends with** where to get it, with a link card.
- **Beats:** about 50% explain, 15% type, at most 30% plain talk.
- **Sets:** `theme: "tech"`, `look: "cool"`, `transition: "slide"`, `auto_zoom: true`, `tighten: true`, `caption_words: 3`, `caption_animation: "pop"`

## Faceless (`faceless`)

For voice-over videos with stock footage, pictures and big text (no one on camera). Every second is a picture: stock clips and photos for every line, big bold text on the key words.

- **Graphics:** big text on the key words, a stat card for each number, a list to sum up.
- **B-roll:** always: a new clip or picture for every line.
- **Camera:** slow pushes and pans on every picture.
- **Sound:** a whoosh between scenes, music carries it.
- **Music:** fits the topic, a little louder than usual.
- **Opens with** a striking picture and a bold line in the first second. **Ends with** a question to comment on, then the ask.
- **Beats:** about 60% explain, 30% type, at most 0% plain talk.
- **Sets:** `theme: "bold"`, `look: "vivid"`, `transition: "dissolve"`, `auto_zoom: true`, `tighten: true`, `caption_words: 2`, `caption_animation: "pop"`, `progress_bar: true`

