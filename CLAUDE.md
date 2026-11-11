# The Waiting Times (nhs-wait-watcher)

NHS waiting-time data made clear for everyone, published at thewaitingtimes.co.uk. Reliability is the point: every published figure comes from re-runnable code over NHS England's own files and must pass the kitchen's gate. See `README.md` for the kitchen, `docs/VOICE.md` for public words, `kitchen/DEFINITIONS.md` for definitions, and the `skills/` folder (`leo-analyst`, `leo-infographic`, `wait-watcher-data-check`).

## Working rules

- Work on a branch. Don't merge, deploy, publish or overwrite a published release without Paul's approval.
- Python: the project `.venv` points at a Python that's gone. Run with `/usr/bin/python3` and `PYTHONPATH=.venv/lib/python3.9/site-packages` (add `.venv-slides/lib/python3.9/site-packages` first for anything that draws with matplotlib).
- Deploying: from `web/`, `netlify deploy --site b881c5d3-beef-4886-85ce-bd44ef20006a --dir dist --functions netlify/functions`. Without `--site` the CLI picks a different project. Leave off `--prod` for a draft; Paul decides when anything goes live.
- Local previews can't serve from `~/Downloads` (macOS blocks it): copy the built files to a scratch folder and serve from there.

## The monthly release

**Read `docs/MONTHLY-RELEASE.md` before any monthly release work.** It holds the approved format (three headlines, the post, one image per headline, the `/monthly-release/` page, the personal repost), the definitions, the checks and the rerun steps. Everything takes a `--month yyyy-mm` input.

When Paul asks for the next release:
1. Check the official source first: NHS England's RTT statistics page and the GOV.UK announcement. Confirm it's live and which month it covers. If it isn't live, say so and stop.
2. If it is, fetch and recalculate everything fresh. Never carry old figures or findings forward. `out/monthly-release/2026-08/` is the reference for shape and look only.
3. Propose three headlines, one short sentence each, and wait for approval before building anything.
4. Build and review one output at a time, starting with the post. Keep replies short, with one next step.
5. Paul reviews everything before anything goes live.

The monthly format overrides some older guidance in `docs/RELEASE-METHOD.md`, `docs/VOICE.md` and `skills/leo-infographic` for the monthly release only. The table at the end of `docs/MONTHLY-RELEASE.md` lists where. Flag any other conflict briefly rather than silently following either.
