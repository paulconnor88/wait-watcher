# Data check: Tuesday teaser video, postcode lottery week (v3, 1 November 2026)

Drafts only. Rendered by `teaser.py` (Python and Pillow, encoded with ffmpeg); no image or video models. Facts are in `facts.json`. Version 3 follows Paul's notes: no source footers, hospital icons in an aligned grid, a slower blocks-to-map transition, a matching graphic, the shading revealed by a north-to-south scan with a legend, the line under the title rather than on its own, a new closing card, and the W-shaped trace drawn like a monitor with the dot as the tip.

| Step | Result | Note |
|---|---|---|
| 1 to 4: sources, code, reconcile, two ways | pass | `kitchen/reconcile.py`: 2,864 of 2,864 exact before rendering. The trust count, the trust-to-area mix, the England total and the shading are read from the kitchen's outputs, not typed. The England total (7,158,164) is read from the flow view's reconciliation row, which asserts it equals NHS England's published figure. |
| 5: definitions | pass | Icons = 129 NHS trusts (acute and specialist) with waits in the August 2026 file; independent providers excluded. Each icon travels to the area holding the most of that trust's waits; no trust needed the fallback. Shading = share of waits over 52 weeks, all departments, by where patients live. |
| 6: kitchen's flags | pass | 5 areas are grey on the shaded map (hospitals that sent no figures held over 2% of waits): Cornwall, Derbyshire, Devon, Northamptonshire and South Yorkshire. With the footers gone, nothing on screen explains the grey. See the note below. |
| 7: claims and voice | pass with four wording changes | See the table. Voice: no em dashes, no exclamation marks, "waits" where the data counts waits. |
| 8: licence | pass | The ONS boundaries licence requires attribution, so one small line stays on the final frame: "Map boundaries: Office for National Statistics, Open Government Licence. Contains OS data © Crown copyright and database right 2026." Fraunces is SIL Open Font License (`fonts/Fraunces-OFL.txt`); Figtree is from the house kit. |
| 9: human eyes | to do | Paul, Macarena. |
| 10: show your working | pass | `facts.json` lists every trust with its area and share, every area's shading value, and the England total with its published match. |

## Paul's wording, checked

| Paul's note | On screen | Why |
|---|---|---|
| "affects or effects" | **affects** | It's the verb: where you live *affects* the wait. "Effects" is the noun. |
| "how quickly you get seen" | **how long you wait** | The figures measure referral to the *start of treatment*, not a first appointment. "Seen" would say something the data doesn't (the same point we made on the intro post). |
| "same treatment, or same condition" | **the same kind of treatment** | The figures are by hospital department (ear, nose and throat; gynaecology; and so on), not by individual treatment or diagnosis. "Same condition" can't be said. "Same kind of treatment" is the honest phrase. |
| "published by hospital & trusts" | **publishes for every hospital trust** | NHS England publishes it by trust (the organisation running the hospitals), not by individual hospital. |
| "map to the 36 NHS England areas" | **England's 36 local NHS areas** | They're the 36 integrated care boards, which we call local NHS areas throughout. "NHS England areas" would suggest NHS England's own regions (there are seven). |
| "the total from our model" | **our England totals** | We rebuild the published figures; we don't model anything. |
| "Thursday: results (LinkedIn) / Friday: opinion (Substack)" | as written | Macarena's Friday piece is a clinician's view with her opinions labelled, so "opinion" is fair. Flag: Friday is still FIX FIRST until she decides on her flags. |

## Claims, line by line

| On screen | Verdict |
|---|---|
| "How where you live in England affects how long you wait for the same kind of treatment." | supported by the findings (Essex against North East and North Cumbria, mouth and jaw). |
| "We took the monthly waiting list data NHS England publishes for every hospital trust." | true: the RTT Full CSV extracts, by provider and treatment function. |
| 129 hospital icons | true: `facts.json`, `nhs_trusts`. |
| "We rebuilt it for England's 36 local NHS areas." | true. |
| "We matched our England totals to NHS England's own figures." 7,158,164 = 7,158,164 | true: the August 2026 commissioner-basis total, both ours and published. |
| "Now we can see how waits for the same kind of treatment differ by where you live." | true. The map shows all departments combined, shaded by year-long waits (0.19% to 5.05%); the shading is revealed by a scan, and the legend under it reads "Fewer" to "More waits over a year". |
| "What the numbers reveal about access to care." | note: differs from the closing-slide tagline ("NHS data, made clear for everyone."). Deliberate? |

**Layout:** every beat frame was checked for text past the 80px margins and for overlapping text: 0 problems. The logo is centred. All text is at least 28px except the final-frame footer (22px).

**Format:** MP4 1080×1350, 30 fps, 34.5 seconds, H.264. GIF 720 wide. Final-frame PNG. No sound.

**Verdict:** pass for review. Not for publication until Paul and Macarena have watched it and Friday's piece is ready.
