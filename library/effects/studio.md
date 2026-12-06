# Studio effects (54)

Ready-made effects that track the face and can sit behind the person: orbiting pictures, glass widgets, comment boxes, tier lists, checklists, magazine covers and more. The full list is on its own page.

| <a href="../../gallery/studio/noise.mp4"><img src="../../gallery/studio/noise.jpg" width="150" alt="studio/noise"></a><br>noise | <a href="../../gallery/studio/lineup.mp4"><img src="../../gallery/studio/lineup.jpg" width="150" alt="studio/lineup"></a><br>lineup | <a href="../../gallery/studio/locked-on.mp4"><img src="../../gallery/studio/locked-on.jpg" width="150" alt="studio/locked-on"></a><br>locked-on | <a href="../../gallery/studio/orbit.mp4"><img src="../../gallery/studio/orbit.jpg" width="150" alt="studio/orbit"></a><br>orbit |
|---|---|---|---|

Click a picture to play its clip.

**Use it for:** Hooks, lists, proof, reveals: see the list.

**In the plan** (inside `"fx": [...]`):

```json
{ "type": "studio", "effect": "orbit", "images": ["shots/1.png", "shots/2.png", "shots/3.png"], "lines": [4, 5] }
```

Optional: `"strength"` (default 1). Place it with `"lines"`, `"all": true` or `"at": "start"`/`"end"`.
