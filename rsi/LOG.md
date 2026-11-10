# RSI log

Scores are out of 100. "Static" is `audit.py`; "rendered" is `browser-checks.js`.

## 2026-11-10, target `v4/` (started as a copy of `v3/`)

| Cycle | Theme | Measured before | Changed | Measured after |
|---|---|---|---|---|
| 1 | Metadata, structure, asset weight | Static 71 (10 of 25 checks failing) | Social-card tags, canonical URL, Person structured data, theme colour, skip link, visible focus outlines, heading order, image dimensions. Photo 310 KB PNG to 13 KB WebP, favicon 297 KB to 16 KB, hero video 1.0 MB to 0.63 MB with fast-start. | Static 100 |
| 2 | Rendered accessibility | Rendered 85 at 1108 px: 38 low-contrast text elements (3.2 to 3.5:1, one at 2.6:1), 13 labels under 11 px, terminal input 19 px tall | Darkened `--muted`, added `--orange-ink` for orange text, raised small labels to 11 px or more, input height 26 px | Rendered 100 at 1108 px and at 385 px. Static still 100. |
| 3 | Sharpen the auditor | The static audit had missed two things: the stale "Version 2" meta description (a path-matching bug) and the low-contrast palette | Fixed the bug; added a `palette-contrast` check (26 checks now) | v4 static 100 including the live link check. Under the sharper audit v3 scores 67, v2 74, v1 62. |

Not measured: contrast for 71 text elements (64 at phone width) that sit on gradients, video or
translucent layers. The phone-width rendered score before cycle 2 was not taken.

Stopped after cycle 3: both audits pass and the Sharpen step found nothing new on v4.

### Open items for Jai

- The social-card image (`v4/assets/og.jpg`) is a frame of the hero video. A designed card with
  your name would work better.
- LinkedIn skills and certifications are still missing; the Toolkit section uses only what the
  site and README already said.
