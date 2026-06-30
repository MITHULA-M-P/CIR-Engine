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
