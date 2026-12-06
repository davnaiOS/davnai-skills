# Flash

A quick bright flash (0.15 s).

<a href="../../gallery/effects/flash.mp4"><img src="../../gallery/effects/flash.jpg" width="220" alt="effects/flash"></a>

**Use it for:** A cut on the beat, a reveal.

**In the plan** (inside `"fx": [...]`):

```json
{ "type": "flash", "lines": [5, 5] }
```

Optional: `"strength"` (default 1). Place it with `"lines"`, `"all": true` or `"at": "start"`/`"end"`.
