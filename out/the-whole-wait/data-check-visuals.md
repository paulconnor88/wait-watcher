# Data check: the whole wait, visuals (5 November 2026)

Scope: `charts/feed` (1080×1350) and `charts/web` (1600×900), 7 pictures × 2 sizes, PNG and SVG, drawn by `draw.py`; alt text in `charts/alt-text.md`. There are no titles: the headline zone is blank on purpose. The words are not written yet.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | The same raw NHS England and ONS files as the findings. The footers name each publication and month, the licence (OGL v3.0) and, on maps, the ONS/OS boundary attribution. |
| 2 Code produces the numbers | pass | Every number, label and boundary is drawn by `draw.py` from `facts.json` and `data/areas.csv`. The independent review matched all 1,258 facts to `areas.csv`. No image model is used. |
| 3 Reconcile | pass | The England column uses the reconciled figures (still waiting 12.2, treated 9.55 weeks, tests 24.7%, GP 57.1% same day). England is now stored to 4 decimal places, so nothing is rounded twice (9.552 → 9.6). |
| 4 Two ways | pass | Totals add up at the precision shown: West Yorkshire 7.1 + GP 0.1 = 7.2; England 9.6 + 0.1 = 9.7; Leicester, Leicestershire and Rutland 12.9 + 0.1 = 13.1; Birmingham and Solihull 8.5 + 0.1 = 8.6. The ten-row and 36-row tables were checked by eye against the findings tables, row by row. |
| 5 Definitions | pass | Footers use the method's definitions: GP from booking; slot issues per 100 direct bookings; tests as the typical wait so far and the share over 6 weeks; the hospital figure as the typical total wait of people treated. |
| 6 Kitchen flags | pass | The five areas with missing hospital figures show as grey or "–" with the reason, not dropped. Slot issues use 42 for England (hospitals that can be matched to areas) and say why; Birmingham's 949 appears only with a booking-setup note (grey on the ladder, "off the scale" on the scatter, capped on the map). |
| 7 Claims | pass | The illustrative label is on every image that shows the journey total. The table footer says the order is set by the hospital wait. Fastest and slowest are named only where both views agree (West Yorkshire and Leicester, Leicestershire and Rutland, Paul's rule). The scatters give r, n and p, say "association, not a cause", and carry the multiple-testing caveat. No staff are named. |
| 8 Licence | pass | OGL v3.0 is stated; ONS/OS attribution is on all three maps. |
| 9 Human eyes | to do | Paul: the layout and the surprise-area pick. Macarena: the tests and GP wording in the footers. |
| 10 Show working | pass | The footers carry measure, period, source and attribution; the fuller method goes on the web page. |

**House style:**
- Paper background, Figtree, The Waiting Times wordmark.
- The layout checker finds 0 problems: nothing past the margins, nothing in the headline zone, no text on text, nothing under the size floor.
- Clay is used at most twice per picture, except on the maps. There the clay ramp, the "Longest" heading and the three labelled values follow the postcode lottery v2 maps you approved.

**Choices made for you (easy to change, one line each in `draw.py`):**
1. **Surprise area: Birmingham and Solihull.** Its GP rung is green (63% on the day the appointment is booked, against 57% for England) and its tests rung is clay (38% waiting over 6 weeks, against 25%). Bristol or Lincolnshire are the alternatives.
2. **Scatter pairs, as the brief asked:** the strongest pair of the four stages (GP against slot issues, r = 0.33, n = 33) and the weakest (GP against the hospital wait, r = 0.17, n = 31). GP is plotted as the same-day share, which ranks areas the same way as the typical days.
3. **Web text floor is 15 pt (about 21 px)**, as on postcode lottery v2. The feed floor is 16 pt (22 px), your stated minimum.

**Verdict: the visuals are fine to review. They are not cleared to publish (FIX FIRST)**, for the same reasons as the findings: rerun on September data or state the months, and get human review. Redraw after any rerun: `draw.py` regenerates all 14 images.
