# Film grain

Fine moving grain.

<a href="../../gallery/effects/grain.mp4"><img src="../../gallery/effects/grain.jpg" width="220" alt="effects/grain"></a>

**Use it for:** A film feel; usually the whole video.

**In the plan** (inside `"fx": [...]`):

```json
{ "type": "grain", "all": true }
```

Optional: `"strength"` (default 1). Place it with `"lines"`, `"all": true` or `"at": "start"`/`"end"`.
