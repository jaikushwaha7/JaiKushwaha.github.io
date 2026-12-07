# RSI: Recursive Self-Improvement loop for the portfolio

RSI is a repeatable way for a coding agent to upgrade this site. Each cycle measures the page, fixes
what the measurement found, proves the fix, and then improves the measurement itself. The last step
is what makes it recursive: every cycle leaves behind a sharper auditor for the next one.

Run it with `/rsi` in Claude Code (optionally `/rsi v4`), or follow the steps by hand.

## The cycle

1. **Measure.** Run both audits on the target page and record the scores.
   - Static: `python rsi/audit.py v4/index.html --links`
   - Rendered: serve the repo (`python -m http.server`), open the page, and evaluate
     `rsi/browser-checks.js` at a desktop width and at 375 px. Before measuring, settle the page:

     ```js
     document.documentElement.classList.add('no-io');
     document.querySelectorAll('.rv').forEach(e => e.classList.add('in'));
     document.head.insertAdjacentHTML('beforeend',
       '<style>*{transition:none!important;animation:none!important}</style>');
     ```

     The contrast check folds cumulative `opacity` into the text colour, so measuring while a
     reveal transition is still running reports an element part-way through its fade and invents
     failures. Disable transitions, then measure.
2. **Pick.** Take the failing checks with the highest weight. One theme per cycle.
3. **Change.** Fix the page. Start a new `vN/` folder only when the user asks for a new version;
   otherwise improve the latest one in place.
4. **Verify.** Re-run both audits. The cycle only counts if no score dropped and the page still
   looks right in the browser at both widths.
5. **Record.** Add a row to `rsi/LOG.md`: what was measured, what changed, before and after.
6. **Sharpen.** Ask what the audits missed this cycle (something found by eye, by the user, or by
   the other audit) and encode it as a new check in `audit.py` or `browser-checks.js`. Fix any
   auditor bug found along the way. Re-run on every version so the scores stay comparable.

## Stop conditions

Stop and report when any of these holds:

- both audits pass and the Sharpen step produced no new finding on the target page;
- three cycles have run in one session;
- the next fix needs a decision or a fact only Jai can supply.

## Rules

- **No invented facts.** Text about Jai comes from the existing site, his README, pages he has
  linked, or what he says. Missing data is asked for, never guessed. (Version 1 still carries
  placeholder certifications and project metrics from an early draft; do not copy them forward.)
- **Scores are evidence, not the goal.** Never weaken or delete a check to raise a score. A check
  may be changed only when it is wrong, and the log says why.
- **Say what was not measured.** The contrast check skips text on gradients, video and translucent
  layers and reports how many elements it skipped. Report that number.
- **Commits and pushes need Jai's go-ahead**, the same as any other change.
- **Older versions are history.** Audit them for comparison; fix them only when asked.
