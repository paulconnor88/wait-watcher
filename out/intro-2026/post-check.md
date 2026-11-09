# Fact and voice check: intro post (Paul's text, 23 October 2026)

Every claim below was checked against the NHS England or government document itself, read in this session. The PDFs were downloaded and their text extracted, and the web pages were fetched. Nothing is from memory. Figures that come from data match our reconciled kitchen output (`kitchen/reconcile.py`: 2,864 checks, all exact).

## Claims

| # | Claim in the post | Figure | Source (exact wording) | Link | Verdict |
|---|---|---|---|---|---|
| 1 | "Every month, NHS England publishes how long people are waiting" | Monthly | Statistical press notice, 8 October 2026: "NHS England released statistics today on referral to treatment (RTT) waiting times", one notice per month | [Press notice, Aug 2026](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/Aug26-RTT-statistical-press-notice-PDF-389K-vjgRdG.pdf) | ✅ True |
| 2 | "There are 7.4 million waits in England" | 7.4 million (7,370,100) | Press notice: "The number of RTT pathways where a patient was waiting to start treatment at the end of August 2026 was 7.4 million", under the heading "figures include estimates for missing trusts" | Press notice (above); [RTT Overview Timeseries, Aug 2026](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx) | ⚠️ **Right figure, wrong basis for our rule.** 7.4m includes NHS England's estimates for four hospitals that sent no figures (Sheffield, Torbay, Plymouth, Northampton). **On the commissioner basis it's 7,158,164, about 7.2 million** (press notice Table 1 "Total 7,158,164"; our figure matches it to the unit). See fix 1. |
| 3 | "Some people are waiting for more than one thing, so that's about 6.2 million people" | 6.2 million | Press notice: "Some patients are on multiple pathways. The number of unique patients is estimated to be around 6.2 million", based on a ratio of 85 unique NHS numbers to 100 waits (Waiting List Minimum Data Set, 30 August 2026) | Press notice (above) | ✅ True. This is NHS England's own estimate, worked out from the 7.4m figure that includes estimates. |
| 4 | "Roughly 1 in 10 of us" | 6.2m ÷ 58.8m = 10.5% (1 in 9.5) | ONS mid-2025 estimate, England: 58,834,800 (ours 58,834,812, the same figure before rounding) | [ONS mid-2025 bulletin table](https://www.ons.gov.uk/download/table?format=csv&uri=%2Fpeoplepopulationandcommunity%2Fpopulationandmigration%2Fpopulationestimates%2Fbulletins%2Fannualmidyearpopulationestimates%2Fmid2025%2Ff31976ab.json) | ✅ True. "Roughly 1 in 10" is a fair rounding: 10.5 in 100 is closer to 1 in 10 than to 1 in 9. |
| 5 | "the NHS aims to start your treatment within 18 weeks" | 18 weeks | NHS England RTT user guidance: "patients have the right to start non-emergency consultant-led treatment within 18 weeks of referral". NHS.uk: "The maximum waiting time for non-urgent, consultant-led treatments is 18 weeks" | [RTT user guidance](https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-statistics-user-guidance/); [NHS.uk waiting times guide](https://www.nhs.uk/nhs-services/hospitals/guide-to-nhs-waiting-times-in-england/); [NHS Constitution](https://www.gov.uk/government/publications/the-nhs-constitution-for-england/the-nhs-constitution-for-england) | ✅ True. "Start" is the right word. Minor: GPs aren't the only people who refer, but "when your GP refers you" is fair everyday framing. |
| 6 | "About four months" | 18 weeks = 126 days | Arithmetic | n/a | ✅ True (4.1 months) |
| 7 | "It knows it won't manage that for everyone, so the target is for 92% of waits to be under 18 weeks" | 92% | RTT user guidance: "at least 92% of patients on incomplete pathways should have been waiting no more than 18 weeks from referral". It "leaves an operational tolerance" for "Patient choice", "Co-operation" (missed appointments) and "Clinical exceptions" | [RTT user guidance](https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-statistics-user-guidance/) | ❌ **92% is right; the reason given isn't.** NHS England says the 8% leeway is for people who choose to wait, miss appointments, or for whom starting within 18 weeks isn't clinically right. It isn't an admission that the NHS can't manage. See fix 2. |
| 8 | "In August, 65% of people on the waiting list had been waiting less than 18 weeks" | 65.2% | Press notice: "In 65.2% of cases the patient had been waiting up to 18 weeks, thus not meeting the 92% standard". Same 65.2% on the commissioner basis (4,667,554 of 7,158,164) | Press notice (above) | ⚠️ **Figure right; "people" should be "waits".** 65% is a share of waits, and the voice guide says never "people" when you mean waits. See fix 3. |
| 9 | "The last time the NHS hit 92% was February 2016" | 92.1% | February 2016 press notice: "At the end of February 2016, 92.1 per cent of patients waiting to start treatment (incomplete pathways) were waiting up to 18 weeks". RTT Annual Report 2018-19: "Nationally, with the exception of February 2016, the operational standard for incomplete pathways has not met been met since November 2015" | [Press notice, Feb 2016](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2015/06/Feb-16-RTT-Stats-PN-publication.pdf); [RTT Annual Report 2018-19](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2019/06/RTT-Annual-Report-2018-19-v0.5.pdf) | ✅ True, as NHS England reported it. One note for the record, not for the post: NHS England's current series that includes estimates for missing trusts shows February 2016 at 91.7%. |
| 10 | "The plan is to reach 70% by March 2027" | 70% | Medium Term Planning Framework 2026/27 to 2028/29 (October 2025), table, "2026/27 target": "Every trust delivering a minimum 7% improvement in 18-week performance or a minimum of 65%, whichever is greater (to deliver national performance target of 70%)" | [Medium Term Planning Framework](https://www.england.nhs.uk/wp-content/uploads/2025/10/medium-term-planning-framework-delivering-change-together-2026-27-to-2028-29.pdf) | ⚠️ **70% confirmed, but "by March 2027" isn't in the document.** The framework sets 70% as the 2026/27 target and names no month. On the same page the cancer targets do say "by March 2027", so the omission looks deliberate. Say "in 2026/27". See fix 4. |
| 11 | "and 92% by March 2029" | 92% | Reforming elective care for patients (January 2025): "92% of patients should wait no longer than 18 weeks from referral to treatment. As set out in the Plan for Change, we will meet this standard by March 2029." The framework: "92% 18-week referral to treatment by the end of 2028/29" | [Reforming elective care for patients](https://www.england.nhs.uk/wp-content/uploads/2023/04/reforming-elective-care-for-patients.pdf); framework (above) | ✅ True |
| 12 | "using NHS England's own figures, checked against their published totals" | n/a | `data/processed/reconciliation.md`: 2,864 checks, 0 failed; August 2026 waits and waits under 18 weeks match to the unit | n/a | ✅ True |
| 13 | "from ambulance response times to hospital inspection ratings" | n/a | The kitchen already collects both (`kitchen/sources/ambulance.py`, `kitchen/sources/cqc.py`), and both are cleared in `kitchen/registry.json` | n/a | ✅ A fair promise. When CQC ratings are used, the post must say "Contains CQC information". |
| 14 | "last redesigned in 2004" | n/a | A joke, not a claim | n/a | ✅ Fine as the post's one wry line. Nobody will read it as a fact. |

Also confirmed: the 18-week figure is the same 65.2% on the commissioner basis and with estimates, so the "65%" holds on either basis.

## Fixes (smallest change that makes each line true)

1. **7.4 million waits.** Either:
   - **(recommended)** Keep 7.4 million and say what it is: "There are 7.4 million waits in England, counting NHS England's estimates for four hospitals that didn't send figures." It pairs with NHS England's own 6.2 million, which is worked out from it. The standing rule allows the headline figure when it's labelled.
   - Or use the commissioner basis: "There are about 7.2 million waits in England." But then 6.2 million people comes from a different basis (with estimates). The matching people figure would be our own estimate (about 6.1 million), not NHS England's.
2. **The aside:** "Some people choose to wait longer, or are better off waiting for medical reasons, so the target is for 92% of waits to be under 18 weeks."
3. **65%:** "In August 2026, 65% of waits had lasted less than 18 weeks."
4. **70%:** "The plan is to reach 70% in 2026/27, and 92% by March 2029."

## Sources

Each publication behind a figure in the post, in the order the figures appear: 7.4 million, 6.2 million → 1 in 10 → 18 weeks, 92% → 65% (the August release again) → February 2016 → 70% and 92% by March 2029. The plan that sets both targets is the Medium Term Planning Framework: 70% as the 2026/27 target and 92% as the 2028/29 target, "by the end of 2028/29". Titles were checked on each publisher's page.

**End of the post:**

Sources: NHS England, Referral to Treatment waiting times, August 2026; Office for National Statistics, Population estimates for the UK, England, Wales, Scotland and Northern Ireland: mid-2025; NHS England, RTT statistics user guidance, definitions, quality and methodological information; NHS England, Referral to Treatment waiting times, February 2016; NHS England, Medium Term Planning Framework – delivering change together 2026/27 to 2028/29.

**First comment:**

Sources:
NHS England, Referral to Treatment waiting times, August 2026: https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/Aug26-RTT-statistical-press-notice-PDF-389K-vjgRdG.pdf
Office for National Statistics, Population estimates for the UK, England, Wales, Scotland and Northern Ireland: mid-2025: https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/bulletins/annualmidyearpopulationestimates/mid2025
NHS England, RTT statistics user guidance, definitions, quality and methodological information: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-statistics-user-guidance/
NHS England, Referral to Treatment waiting times, February 2016: https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2015/06/Feb-16-RTT-Stats-PN-publication.pdf
NHS England, Medium Term Planning Framework – delivering change together 2026/27 to 2028/29: https://www.england.nhs.uk/wp-content/uploads/2025/10/medium-term-planning-framework-delivering-change-together-2026-27-to-2028-29.pdf

Notes:
- The August 2026 and February 2016 links go to NHS England's statistical press notices, which state the figures directly.
- "Reforming elective care for patients" (January 2025) is where "by March 2029" first appeared. The framework sets both targets, so it's the one listed.
- The framework's title contains an en dash (–), as published. The voice guide bans em dashes (—), so it's allowed.

## Voice check (docs/VOICE.md)

| Check | Result |
|---|---|
| Em dashes, "This isn't X, it's Y", rhetorical questions, exclamation marks | None |
| Banned words ("dive into", "unpack", "insights", "landscape", "game-changer", "crucial", "passionate", "journey") | None. "We'll dig into" is a near-miss for "dive into"; it passes, but "we'll look at" is plainer. |
| NHS jargon (RTT, pathway, median, ICB, trust) | None |
| "In every 100" in prose | None |
| Waits vs people | ❌ "65% of people on the waiting list" (fix 3) |
| Reader put in it once | ✅ "Roughly 1 in 10 of us" |
| One aside, one wry line at most | ✅ One of each (the aside needs fix 2) |
| No causes, blame, cheerleading or doom | ✅ |
| Spoken pivot, ends with what happens next and "Follow for more." | ✅ The independence line sits between what happens next and "Follow for more."; that reads well. |
| First two lines earn the click; no bold, bullets, emoji; hashtags at most three | ✅ No hashtags yet. |

## Data check

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England press notices (August 2026, 8 October 2026; February 2016), RTT Overview Timeseries (August 2026), RTT Annual Report 2018-19, RTT user guidance, *Reforming elective care for patients* (January 2025), *Medium Term Planning Framework* (October 2025), ONS mid-2025 estimates. All official; links above. |
| 2 Code produces the numbers | pass | `out/intro-2026/compute.py` → `facts.json`. The 6.2 million is quoted from NHS England. |
| 3 Reconcile to published totals | **fix** | Our August 2026 figures match to the unit (7,158,164; 4,667,554). But the post quotes 7.4 million, the headline with estimates, without saying so. The rule says England totals are on the commissioner basis and the headline is named only when labelled (fix 1). |
| 4 Two ways | pass, one to do | 65.2% appears three ways (ours, the timeseries, the press notice). Still to do: one hand recompute. |
| 5 Definitions | **fix** | "People" used for a share of waits (fix 3). |
| 6 Kitchen's flags | pass | Four trusts missing in August 2026; England figures are unaffected on the commissioner basis, and 7.4m covers them with estimates. |
| 7 Claims | **fix** | The reason given for 92% contradicts NHS England's own explanation (fix 2). "By March 2027" isn't in the plan (fix 4). Everything else checks out. Voice: banned words absent; one people/waits slip. |
| 8 Licence and attribution | pass | Open Government Licence (NHS England, ONS). No CQC data used yet. |
| 9 Human eyes | to do | Macarena: the 18-week explanation and the "choose to wait" line especially. Leo: method. |
| 10 Show your working | pass | `method.md`; the first comment carries sources. |

**Verdict: FIX FIRST.**

**Update, 23 October 2026:** Paul chose to keep 7.4 million, labelled. All four fixes are now in `post.md`, and slide 3's subtitle carries the same label. The corrected post was re-scanned: no banned words, and waits and people are used correctly. What's left before posting: human review and one hand recompute.

Fixes needed:
1. Label the 7.4 million, or switch to 7.2 million (Paul to choose).
2. Rewrite the aside about 92%.
3. "65% of waits", not "of people".
4. "70% in 2026/27", not "by March 2027".
5. Human review and one hand recompute.

Human review: Macarena to do, Leo to do.
