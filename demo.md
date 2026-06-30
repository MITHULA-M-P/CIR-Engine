# Demo video outline (~2 min)

A talking-points outline for the screen recording — not a transcript, just structure.

1. **(15s) What this is** — one-line pitch: turns CSV + ATS JSON + GitHub into one canonical,
   explainable candidate profile, with a runtime-configurable output shape.

2. **(35s) Run end-to-end on the default schema**
   ```bash
   python3 -m src.main --csv data/input/recruiter.csv --ats data/input/ats_blob.json \
     --github-fixture data/input/github_profile.json --config config/default.json
   ```
   Point at: Asha's profile merged across all 3 sources; `provenance` showing
   `current_company` resolved via `source_priority_tiebreak` (CSV "Initech" vs ATS "Globex
   Corp" — pick whichever conflict is live in your fixtures) with confidence dropped to 0.3;
   `skills` showing Python at 0.9 confidence (2 sources) vs single-source skills at 0.5.

3. **(35s) Run with a custom config — the "required twist"**
   ```bash
   python3 -m src.main --csv data/input/recruiter.csv --ats data/input/ats_blob.json \
     --github-fixture data/input/github_profile.json --config config/recruiter_view.json
   ```
   Show the SAME canonical data reshaped: renamed `primary_email` (from `emails[0]`),
   flattened `skills[].name`, provenance turned off, `on_missing: omit` dropping Rohan's
   empty `skills` key entirely instead of nulling it. Same engine, zero code changes.

4. **(20s) One design decision I'm proud of**
   Suggested talking point: separating `policies/` (decisions: who wins a conflict, how
   confidence is scored) from `services/` (mechanics: how observations are grouped/iterated).
   Swapping the conflict-resolution strategy means editing one file in `policies/merge_policy.py`,
   never touching the resolver's iteration logic.

5. **(15s) One edge case I handled**
   Suggested talking point: a missing or malformed source file doesn't crash the run —
   each reader catches its own errors and returns an empty list; show `--csv` pointed at a
   nonexistent path still producing valid output for the other sources.

6. **(close)** Mention tests: `python3 -m unittest discover -s tests -v` — 20 tests passing,
   including the gold-profile test that locks in the conflicting-source resolution behavior.
