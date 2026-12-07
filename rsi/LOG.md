# RSI log

Scores are out of 100. "Static" is `audit.py`; "rendered" is `browser-checks.js`.

## 2026-12-07 (later), contrast pass across `v2/`–`v5/`

Jai asked for the four failing contrast colours to be fixed in every version. Verifying the fix
turned up three more real failures and one genuinely broken piece of content.

| Cycle | Theme | Measured before | Changed | Measured after |
|---|---|---|---|---|
| 1 | The four requested colours | Terminal placeholder 2.9:1, terminal hint 4.1:1, contact eyebrow 3.8:1, contact paragraph 4.2:1 | Placeholder `.5`→`.82` alpha, hint `opacity .6/.7`→`.88`, contact eyebrow and paragraph `.8`/`.88`→`.96` | All four pass; contact surface minimum 4.60:1 |
| 2 | The rest of the terminal | Measuring the fix found the pink accent (`$` prompt, command names) at 3.88:1 and the title bar at 4.15:1 | Terminal pink `var(--pink)`→`#ffd0ea` (scoped to the terminal, `--pink` unchanged site-wide); title bar opacity `.7`→`.85`; `.term-out .d` moved from `opacity` to an explicit `#d6dfec`, because opacity multiplies down the tree and was dimming the nested `.c` accent twice | Terminal surface minimum 4.60:1, zero failures |
| 3 | Sharpen, then fix what it found | `solidBg()` returned null for any translucent ancestor, so text on the terminal and other glass panels was never measured — which is why cycles 1 and 2 needed Jai to spot them | Rewrote `solidBg()` to composite translucent layers onto the first opaque ancestor; folded cumulative `opacity` into the text colour. Unverifiable on v5 dropped 81 → 43 | Sharpened check immediately found `.bht p` painting white text inside the white `.paper` card at **1.00:1** — the HERE Hackathon sentence has been invisible in v2–v5 since it was written, with only the highlighted name showing. Fixed with `.paper .news { color: var(--ink) }`, now 7.4:1 |

Rendered scores under the sharpened check (it measures far more than before, so these are not
comparable with the older 100s): v5 92, v4 92, v3 85, v2 85 at 1320 px; v5 and v4 92 at 386 px.
Static `audit.py` unchanged: v5 100, v4 100, v3 67, v2 74, v1 62.

Not measured: 43 text elements on v4/v5 still sit on gradients, images or video and are reported
as unverifiable. The SVG exploded figure's fills are outside the check entirely.

### Open items for Jai

- Three real AA misses remain, identical in v4 and v5 and untouched here because they are design
  colours rather than the reported bug: `.eco-card .num` at 3.50:1 on the violet card and 4.24:1
  on the orange one (`opacity: .75` on the card numbers), and `.work-card .tag` at 4.23:1
  (`--orange-ink` on a 14%-orange chip). All are small decorative labels. Say the word and I will
  raise them.
- v2 and v3 carry 35 and 44 contrast failures respectively, mostly the old `--muted: #8a8890`
  that v4 already replaced with `#6b6972`. Left alone: older versions are history.

## 2026-12-07, target `v5/` (started as a copy of `v4/`)

New version built on request: the page drawn as an exploded assembly. Not a repair cycle, but it
went through the same Measure / Verify / Sharpen steps.

| Cycle | Theme | Measured before | Changed | Measured after |
|---|---|---|---|---|
| 1 | Build v5, hold v4's scores | v5 inherited v4's static 100 | Added the exploded-view section (scroll-driven isometric stack of nine parts, trail lines, numbered balloons, parts list), balloon callouts on all nine sections, and a fixed assembly rail. Updated canonical/OG/JSON-LD to `/v5/` and the meta description. | Static 96 → 100 after shortening the meta description to 150 characters |
| 2 | Verify the new section renders | Rendered 96 at 1320 px: 3 tap targets reported as 12×38 | No page change: the three were the ID-card back's social links, really 38×38, measured while the card sat at `--ry: 107deg`. A flat projection of a 3D-rotated card is not its tap target. | Rendered 100 at 1320 px and at 386 px |
| 3 | Sharpen the auditor | The tap-target check had no notion of 3D transforms, so its result depended on where the page happened to be scrolled | Added a `rotated3d()` ancestor walk to `browser-checks.js`; elements inside a rotated `matrix3d` are skipped | Re-run on every version: v5 100, v4 100, v3 85 at 1320 px |

Not measured: contrast for 81 text elements at 1320 px (64 at phone width) sitting on gradients,
video or translucent layers. The exploded figure is an SVG, so its slab fills and trail lines are
not covered by the text-contrast check at all; the balloon numbers are, and pass.

Why the auditor changed rather than the page: v4 scored 100 on this check only because the earlier
run happened at a scroll position where the ID card was near flat. The check was giving a different
answer for the same markup depending on scroll — a bug, not a finding.

### Open items for Jai

- The `impeccable` design detector finds **28 anti-patterns in v4 and 28 in v5**; diffing the two
  shows the exploded view introduced none of them. They are all v2's design language: gradient
  headline text, the hero eyebrow, kickers above headings, the marquee, the pulsing availability
  dot, Geist as the face, 11px labels. Left as designed — these are Jai's calls, not auditor bugs.
- Done — see the 2026-12-07 contrast cycle above.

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
