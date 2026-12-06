# Camera shake

A short handheld shake.

<a href="../../gallery/effects/shake.mp4"><img src="../../gallery/effects/shake.jpg" width="220" alt="effects/shake"></a>

**Use it for:** Impact moments, punchlines, surprises.

**In the plan** (inside `"fx": [...]`):

```json
{ "type": "shake", "lines": [8, 8] }
```

Optional: `"strength"` (default 1). Place it with `"lines"`, `"all": true` or `"at": "start"`/`"end"`.
