# Data check: flow view (level one), findings and Lab prototype (1 November 2026)

Scope: `findings.md`, the three review charts (`charts/`), and the Lab page `#/flow` (not linked from the Lab home or nav).

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | RTT Full CSV extracts, March 2024 to August 2026 (revised where republished), OGL v3.0. New RTT Periods are Part_3 of the same files. The registry entry `rtt_new_periods` is added; the licence was printed from the RTT entry (same files). The coverage summary is appended. |
| 2 Code | pass | `compute.py` → `analyse.py` → `lab_data.py` / `draw.py`. Every on-screen and chart number is read from the data files, none typed. |
| 3 Reconcile | pass | `kitchen/reconcile.py`: 2,864 of 2,864 exact (1 November). Flow England totals: 150 of 150 exact against the RTT Overview Timeseries (referrals in, admitted, non-admitted, waiting, under 18 weeks; every month April 2024 to August 2026, plus March 2024). |
| 4 Two ways | pass | Hand recounts with the csv module (`spot_check.py`), August 2026, both match: Essex mouth and jaw (1,887 / 250 / 967 / 10,146) and Gloucestershire Hospitals, all departments (17,035 / 2,637 / 7,683 / 66,529). The Lab's England August row equals `facts.json`. |
| 5 Definitions | pass with changes | "People treated" is shown as **"seen or treated"**, with a note: non-admitted completed pathways include discharge after being seen and decisions not to treat. "People waiting" is labelled as waits. "Net flow" is replaced by the list's actual change, with **other removals** shown as a fourth line (agreed 1 November). |
| 6 Kitchen's flags | pass | "Check before using" providers and the four missing trusts are left out. Area months where hospitals that sent no figures held over 2% of waits are blank, as are Frimley areas before April 2026. Units with too few to report are listed by name only. |
| 7 Claims and voice | pass | Labels are on screen: "at today's rate of treatment", "Not a forecast", "other removals" with its definition, "Capacity isn't published, so this view can't say why a list changed". No "predict" or "efficiency". "Capacity" appears only to say it isn't published. Sentences come from three fixed templates. Local views carry the transfer warning. |
| 8 Licence | pass | The source line names NHS England and OGL v3.0 on the page and in the CSV header. |
| 9 Human eyes | to do | Macarena, then the radiologist. Leo on the other-removals method. |
| 10 Show your working | pass | `method.md`, `facts.json` and the downloadable CSV per view; alt text for the three charts is in `charts/alt-text.md`. |

## Acceptance criteria (spec section 5)

| Criterion | Result |
|---|---|
| England reconciles every month; reconcile.py passes | yes: 150 of 150; 2,864 of 2,864 |
| Two hand spot checks | yes: one area × department, one trust |
| Derived numbers labelled on screen | yes |
| No "forecast", "predict", "efficiency" or "capacity" as if measured | yes. "Not a forecast" and "capacity isn't published" are the only uses. |
| Small numbers shown as "too few to report" | yes, listed under "Not shown: too few to report, or figures missing" |
| Data check written | this file |
| Three review charts in house style | yes: `charts/1-england-over-time`, `2-months-to-clear`, `3-march` (layout check: 0 problems) |

## Changes from the spec (agreed 1 November 2026)

- **Four numbers, not three:** other removals added as the "second plughole".
- **"Seen or treated" for "people treated".**
- **The list's actual change in place of net flow.** Referrals in exceeded seen or treated in all 29 months, so net flow alone would say every list is always filling.

## Known issues to raise in review

- **Local swings:** other removals swing month to month, and can go below zero, for single areas and hospitals. That's from transfers and recording practice. The page warns about it, but the radiologist may want local views hidden until it's understood.
- **Chart 1's list panel** starts at 6.5 million, not zero, to show the change. It's labelled on the axis; fine for review, not for the feed.
- **Months to clear for small or clinic-heavy departments** is a ratio of mixed activity; read it with care.

**Verdict:** the findings and the prototype are **fit for review by Macarena and the radiologist**. Not for publication; not linked from the Lab home.
