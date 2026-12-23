"""The rules that belong to the Arena page. The base look (colours, banner, fonts) is theme.py, copied from project 02.
Colours come only from the token variables, never raw hex values."""

ARENA_CSS = """
.gradio-container { max-width: 1040px !important; }
.ptw-banner { border-radius: 16px; margin-bottom: 8px; }

/* inputs */
#prompt, #api-key { border: 1px solid var(--ptw-border-control) !important; border-radius: 10px !important; background: var(--ptw-surface); }
#prompt:focus-within, #api-key:focus-within { outline: 3px solid var(--ptw-accent); outline-offset: 2px; }
#key-box button { min-height: 44px; }

/* the Start battle button */
#battle { min-height: 54px; border-radius: 12px; font-size: 17px; font-weight: 700; background: linear-gradient(100deg, var(--ptw-banner-start), var(--ptw-banner-end)) !important; box-shadow: 0 3px 0 var(--ptw-accent-hover); transition: transform 120ms ease, box-shadow 120ms ease; }
#battle:hover { transform: translateY(-1px); }
#battle:active { transform: translateY(2px); box-shadow: 0 1px 0 var(--ptw-accent-hover); }

/* the result areas take their width from the page, not from their content (a wide score table made the phone page scroll sideways) */
#answers, #reveal, #status { contain: inline-size; }

/* the two answers */
.arena-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.arena-card { min-width: 0; background: var(--ptw-surface); border: 1px solid var(--ptw-border-soft); border-radius: 14px; padding: 20px 24px; margin: 0 0 12px; }
.arena-card h2 { font-family: var(--ptw-serif); font-size: 22px; margin: 0 0 8px; }
.arena-card h3 { font-family: var(--ptw-serif); font-size: 18px; margin: 0 0 8px; }
.arena-card ol { margin: 0; padding-left: 20px; }
.arena-text { overflow-wrap: anywhere; line-height: 1.6; }
.arena-answer { margin: 0; }
.arena-error { background: var(--ptw-error-bg); color: var(--ptw-error-text); border-color: var(--ptw-error-text); border-left-width: 4px; }
.arena-error h2, .arena-error p { color: var(--ptw-error-text); }
.arena-reveal { border-left: 4px solid var(--ptw-accent); }
.arena-note { color: var(--ptw-muted); font-size: 14px; margin: 6px 0; }
.arena-verdict { font-weight: 600; margin: 12px 0 0; }

/* the four vote buttons */
#votes { gap: 10px !important; flex-wrap: wrap; }
.arena-vote { min-height: 52px; border-radius: 12px !important; border: 1px solid var(--ptw-border-control) !important; background: var(--ptw-surface) !important; color: var(--ptw-text) !important; font-weight: 600; box-shadow: 0 2px 0 var(--ptw-border-soft); }
.arena-vote:hover { border-color: var(--ptw-accent) !important; color: var(--ptw-accent) !important; }

/* the score table: it scrolls inside its own box, and Gradio's dark default table borders are turned off */
.arena-table-wrap { overflow-x: auto; }
.arena-table { width: 100%; border-collapse: collapse; font-size: 15px; border: none !important; }
.arena-table tr { border: none !important; }
.arena-table th, .arena-table td { padding: 8px 10px; text-align: left; border-top: none !important; border-left: none !important; border-right: none !important; border-bottom: 1px solid var(--ptw-border-soft) !important; }
.arena-table thead th { color: var(--ptw-muted); font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em; }

@media (max-width: 760px) {
  .arena-grid { grid-template-columns: minmax(0, 1fr); }
}
"""
