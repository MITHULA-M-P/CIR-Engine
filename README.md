<<<<<<< HEAD
# CIR-Engine
=======
# Candidate Identity Resolution Engine

Multi-source candidate data transformer — Eightfold Engineering Intern assignment.

Turns messy, conflicting candidate data from a Recruiter CSV (structured), an ATS JSON blob
(semi-structured, mismatched field names), and a GitHub profile (unstructured) into one
canonical, explainable profile — with a runtime-configurable projection layer that reshapes
the output without touching engine code.

## Quick start

No external dependencies — standard library only, Python 3.9+.

```bash
cd candidate-identity-resolution-engine
python3 -m src.main \
  --csv data/input/recruiter.csv \
  --ats data/input/ats_blob.json \
  --github-fixture data/input/github_profile.json \
  --config config/default.json \
  --out data/output/default_output.json
```

Run with the custom config to see the projection layer reshape the same canonical record:

```bash
python3 -m src.main \
  --csv data/input/recruiter.csv \
  --ats data/input/ats_blob.json \
  --github-fixture data/input/github_profile.json \
  --config config/recruiter_view.json \
  --out data/output/recruiter_view_output.json
```

Omit `--config` to use the built-in default schema. Omit `--out` to print to stdout.
Any of `--csv`, `--ats`, `--github-fixture` / `--github-user` may be omitted — missing
sources are skipped, not fatal. Add `--trust-report` to include the optional, additive
verification/trust-report block per candidate (verified vs single-source skills, GitHub-only
evidence, unresolved conflicts) — this is a bonus output, not part of the required schema.

To use live GitHub data instead of the offline fixture:
```bash
python3 -m src.main --csv data/input/recruiter.csv --github-user octocat --config config/default.json
```
(Set `GITHUB_TOKEN` env var to avoid public API rate limits.)

### Run tests
```bash
python3 -m unittest discover -s tests -v
```
20 tests: merge-policy conflict resolution (incl. the gold-profile conflicting-source edge
case), phone/date/skill normalization, and an end-to-end run against the sample fixtures.

## Pipeline

```
Readers (CSV / ATS / GitHub)
        │  emit Observation{field, raw_value, source, source_record_id}
        ▼
   Extractor          — runs all readers, never lets one failure stop the others
        ▼
   Normalizer          — per-field normalization (phone→E.164, dates→YYYY-MM, skills→canonical)
        ▼
   EvidenceBuilder      — groups normalized Observations into one CandidateEvidenceStore per
        │                 candidate (identity matching lives here, not in the resolver)
        ▼
   CandidateEvidenceStore — pure data model: every fact seen, organized by field/value, before
        │                    any decision is made
        ▼
   Resolver             — reads the EvidenceStore, decides each field's winner via merge_policy,
        │                 scores confidence via confidence_policy
        ▼
   CanonicalProfile     — one fixed internal record per candidate (matches assignment schema)
        ▼
   Projector            — reshapes per the runtime OutputConfig (subset/rename/normalize/
        │                 provenance+confidence toggles/missing-value policy)
        ▼
   Validator             — checks projected output against the config-derived shape
        ▼
   JSON output  ──(optional --trust-report)──▶  VerificationSummary reads the SAME
                                                  CandidateEvidenceStore, no duplicate logic
```

The `CandidateEvidenceStore` is the key architectural decision: instead of the Resolver
re-deriving candidate groupings from a flat `List[Observation]` (and any analyzer needing to do
the same work again), every Observation is organized once, by `EvidenceBuilder`, into a shared
structure that both the Resolver (decides what wins) and `VerificationSummary` (explains what
was seen) read from. Neither owns the grouping logic; both consume it.

## Architecture / folder structure

```
src/
  readers/      source-specific parsing only; all emit Observation lists, never raise
  models/       data shapes: Observation, CanonicalProfile, Provenance, Confidence, OutputConfig,
                CandidateEvidenceStore (groups Observations by field/value, no decision logic)
  services/     pipeline mechanics: extractor, normalizer, evidence_builder, resolver, projector,
                validator, confidence_service
  policies/     decision logic: merge_policy (who wins a conflict), source_priority (tiebreak order),
                confidence_policy (the scoring formula)
  analyzers/    optional/additive: verification_summary (the bonus "trust report", reads the
                same CandidateEvidenceStore the resolver used)
  utils/        dependency-free normalization helpers: phone, date, skill-alias map, candidate_id hashing
config/         default.json (matches built-in default schema) and recruiter_view.json (custom projection demo)
data/input/     sample fixtures: recruiter.csv, ats_blob.json, github_profile.json
data/output/    sample outputs produced by the commands above
tests/          unit tests + gold-profile + evidence-store tests
```

The split between `services/` (mechanics) and `policies/` (decisions) is deliberate: `resolver.py`
only knows *how* to group and iterate observations, `merge_policy.py` and `source_priority.py` decide
*which value wins*. Swapping the conflict-resolution strategy means editing one file in `policies/`,
not `resolver.py`.

## Canonical schema & normalization

Matches the assignment's default schema as-is (`candidate_id`, `full_name`, `emails[]`, `phones[]`,
`location`, `links`, `headline`, `years_experience`, `skills[]`, `experience[]`, `education[]`,
`provenance[]`, `overall_confidence`).

- **Phones** → E.164 (`+<country><digits>`). Dependency-free best-effort parser (no `phonenumbers`
  lib, to keep the project installable offline); assumes a configurable default country code only
  for bare 10-digit numbers, documented in `utils/phone_utils.py`.
- **Dates** → `YYYY-MM`. Handles ISO, `"Jan 2024"`, `"MM/YYYY"`, bare years; `"Present"`/`"Current"`
  are treated as an ongoing role (`end: null`), not a parse failure.
- **Skills** → canonicalized via a static alias map (`utils/skill_mapper.py`) — e.g. `js`→`JavaScript`,
  `py`→`Python`. Unmapped skills are title-cased and kept (real evidence, just not yet in the taxonomy),
  never dropped.
- **candidate_id** → deterministic SHA-256-derived hash of the best available identity key
  (email > name+github > name alone), so re-runs on the same input always produce the same id.

## Merge / conflict resolution policy

**Match key:** primary email (normalized, lowercased) where available; same-row observations
without their own email are linked via the row's `full_name`; GitHub (which has no email) is
bridged into the right group by exact normalized name match against an already-anchored group.
No fuzzy/ML matching — deliberately simple and explainable (see Edge Cases).

**Per-field winner** (`policies/merge_policy.py`):
1. **Majority agreement** — if ≥2 sources agree on a normalized value, it wins (`confidence 0.9`).
2. **Single source only** — if only one source has a value, it's kept but flagged (`confidence 0.5`).
3. **Genuine conflict** — no majority, sources disagree → resolved via a fixed priority order
   (`confidence 0.3`, never silently dropped or invented):
   - identity fields (name/email/phone/company/title): `csv > ats > github`
   - evidence fields (skills/projects): `github > csv > ats` — code-derived evidence is harder to
     fabricate than self-reported text.

`overall_confidence` is the mean of all populated per-field confidence scores (`confidence_service.py`).

## Runtime configurable output

`models/output_config.py` parses and validates a config (see `config/recruiter_view.json` for an
example matching the assignment's spec) into a typed `OutputConfig`. `services/projector.py` is the
*only* place that consumes it: it resolves each field's `from` path against the canonical record
(supports `emails[0]` indexing and `skills[].name` list-flattening), applies any `normalize` override,
and applies `on_missing` (`null` | `omit` | `error`) per field. `services/validator.py` then checks the
projected output against the same config before it's returned. The exact same engine code path
produces both the default schema and any custom config — see the two example runs above.

## Edge cases handled

1. **Missing/corrupt source file** — each reader catches its own I/O and parse errors and returns
   an empty Observation list; the run continues with whatever sources succeeded (see `--csv` pointed
   at a nonexistent path, or a malformed ATS JSON file — both tested manually, no crash).
2. **Conflicting identity fields** (e.g. `current_company`: CSV says "Initech", ATS says "Globex
   Corp") — both retained in `provenance.all_sources`, the priority order decides the output value,
   confidence drops to 0.3 to signal the disagreement downstream. Covered by
   `tests/test_gold_profile.py::test_conflicting_company_resolved_via_priority_with_low_confidence`.
3. **Same person, no shared identity key** — GitHub has no email, so it's linked to the right
   candidate via exact normalized full-name match against an already email-anchored group; if no
   name match exists either, it becomes its own (correctly separate) candidate rather than risking
   an incorrect merge.
4. **Malformed phone/date strings** — normalizers return `None` rather than guessing; the field
   surfaces as `null` in output, never an invented value.
5. **Sparse candidate** (e.g. CSV-only, no GitHub/ATS match) — degrades gracefully to nulls/empty
   lists for unavailable fields rather than crashing or fabricating data; see Rohan Singh in the
   sample output.

## Frontend (manual-upload demo UI)

`frontend/index.html` is a single, self-contained file — no build step, no server, no
dependencies. Open it directly in a browser (double-click, or `python3 -m http.server` from
the `frontend/` folder and visit `localhost:8000`).

It reimplements the entire pipeline (readers → normalizer → evidence builder → resolver →
timeline-conflict analyzer → verification summary → projector) in vanilla JavaScript, running
**entirely client-side** — no data leaves your browser except an optional live GitHub API call.
This was verified to produce byte-identical results to the Python implementation against the
same sample fixtures (see `frontend/` testing notes below, or just compare its output to
`data/output/default_output.json`).

What it does:
- Upload a Recruiter CSV, an ATS JSON blob, a GitHub profile (as a fixture JSON or a live
  username), and paste resume text — all four source types, manually provided.
- Resume parsing is a lightweight addition over the Python implementation (which descopes
  resumes): a keyword match against the skill-alias dictionary, plus regex extraction of
  email/phone, so resume can act as a genuine 4th evidence source for cross-checking.
- Renders each resolved candidate as a profile card with per-field "stamps" — Verified /
  Single source / Conflict — derived directly from `merge_policy`'s resolution method, exactly
  matching the provenance the backend produces.
- **Timeline Consistency analyzer (new)** — flags overlapping employment windows at different
  companies (e.g. two full-time roles with conflicting date ranges), surfaced as a banner on
  the candidate card. This is the one scenario from the 24-scenario list that wasn't built in
  the Python repo; it's implemented here as `detectTimelineConflicts()`, reading the same
  resolved `experience[]` array the canonical profile already produces — no new pipeline stage.
- A live "Configurable Output" tab: edit the runtime config JSON and reshape the same resolved
  candidates instantly, demonstrating the projection layer requirement interactively.
- A Provenance tab listing, for every field, the winning source, all sources that had a value,
  and the resolution method — the explainability requirement, browsable rather than just JSON.

### Known frontend limitations (be upfront about these)
- Resume parsing is intentionally naive (keyword/regex matching, not NLP) — good enough to
  demonstrate a 4th source, not production-grade extraction.
- Candidate-id hashing uses a simple non-cryptographic hash (not SHA-256 like the Python
  version) since this runs in-browser without subtle-crypto wiring — still deterministic for
  the same inputs, just not bit-identical to the Python `candidate_id` values.
- No persistence — refreshing the page clears everything; this is a demo surface, not a stored
  database.

## Deliberately descoped (see design PDF §7 for full reasoning)


- **LinkedIn** — not implemented (ToS/scraping risk).
- **Resume PDF/DOCX parsing** — not implemented in this pass; `readers/` has no resume reader.
  The assignment's "at least one structured + one unstructured" requirement is satisfied by
  CSV (structured) + ATS JSON (semi-structured) + GitHub (unstructured).
- **Fuzzy/ML entity resolution** — exact normalized-name matching only, no similarity scoring.
- **Historical confidence calibration / feedback loops** — noted as future work, not built.
- **UI** — CLI only, per the assignment's stated priority ("a clean CLI is completely sufficient").

## Known limitations

- `years_experience` is always `null` — no reader currently supplies enough structured tenure data
  to compute it reliably without risking a fabricated number; left null rather than estimated.
- `location` is always null in this sample run — none of the three implemented sources/fixtures
  populate it; the field and its normalizer (`ISO-3166 alpha-2`) are wired up and ready, just unused
  until a location-bearing source is added.
- Phone normalization assumes a single default country code for bare 10-digit numbers
  (configurable in `utils/phone_utils.py`); a production version would take this from source context.
>>>>>>> adda4cc (Project CIR Engine commited)
# CIRE Frontend (demo UI)

Single-file, no-build, no-server-required HTML app. Open `index.html` directly in any browser,
or serve it locally:

```bash
cd frontend
python3 -m http.server 8000
# visit http://localhost:8000
```

## Try it with the sample data
Files in `sample-data/` are the same fixtures used by the Python repo's tests:
- `recruiter.csv` — upload under "Recruiter CSV"
- `ats_blob.json` — upload under "ATS JSON"
- `github_profile.json` — upload under "GitHub" (leave on "Upload JSON" mode)
- Resume — paste any text mentioning skills like "Python, Kafka, Docker" to see resume-as-source in action

Click "Run verification" and you should see Asha Verma's profile resolve with a stamped
`current_company` conflict (CSV "Initech" vs ATS "Globex Corp") — the same conflict the Python
gold-profile test asserts on.

See the main project README's "Frontend" section for the full feature breakdown and known
limitations.
#commands
 
 py -m src.main --csv data/input/recruiter.csv --ats data/input/ats_blob.json --github-fixture data/input/github_profile.json --config config/default.json --out data/output/default_output.json

 py -m src.main --csv data/input/recruiter.csv --ats data/input/ats_blob.json --github-fixture data/input/github_profile.json --config config/recruiter_view.json --out data/output/recruiter_view_output.json

py -m src.main --csv data/input/recruiter.csv --ats data/input/ats_blob.json --github-fixture data/input/github_profile.json --config config/default.json --trust-report --out data/output/default_output_with_trust.json

py -m unittest discover -s tests -v

cd frontend && py -m http.server 8000
