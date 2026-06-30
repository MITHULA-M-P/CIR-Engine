"""
CLI entry point: Observe -> Extract -> Normalize -> Resolve -> Confidence ->
Project -> Validate -> Output.

Usage:
  python -m src.main --csv data/input/recruiter.csv \
                      --ats data/input/ats_blob.json \
                      --github-fixture data/input/github_profile.json \
                      --config config/default.json \
                      --out data/output/profiles.json

  # Or use a live GitHub username instead of a fixture:
  python -m src.main --csv data/input/recruiter.csv --github-user octocat ...

All source flags are optional -- missing ones are simply skipped (robustness
constraint: a missing source must not crash the run).
"""
import argparse
import json
import logging
import sys
from typing import List

from src.readers.csv_reader import CSVReader
from src.readers.ats_reader import ATSReader
from src.readers.github_reader import GitHubReader
from src.readers.source_reader import SourceReader
from src.services.extractor import extract_all
from src.services.normalizer import normalize_all
from src.services.evidence_builder import build_evidence_stores
from src.services.resolver import resolve_all
from src.analyzers.verification_summary import summarize
from src.services.projector import project, ProjectionError
from src.services.validator import validate, ValidationError
from src.models.output_config import OutputConfig, InvalidConfigError

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("main")


def build_readers(args) -> List[SourceReader]:
    readers: List[SourceReader] = []
    if args.csv:
        readers.append(CSVReader(args.csv))
    if args.ats:
        readers.append(ATSReader(args.ats))
    if args.github_fixture:
        readers.append(GitHubReader(fixture_path=args.github_fixture))
    elif args.github_user:
        readers.append(GitHubReader(username=args.github_user))
    if not readers:
        logger.warning("No sources provided -- pipeline will produce an empty result.")
    return readers


def load_config(path: str) -> OutputConfig:
    if not path:
        logger.info("No --config given, using built-in default schema.")
        return OutputConfig.default()
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        return OutputConfig.from_dict(raw)
    except FileNotFoundError:
        logger.error(f"Config file not found: '{path}'")
        sys.exit(1)
    except (json.JSONDecodeError, InvalidConfigError) as e:
        logger.error(f"Invalid config '{path}': {e}")
        sys.exit(1)


def run(args) -> List[dict]:
    readers = build_readers(args)
    observations = extract_all(readers)
    observations = normalize_all(observations)
    evidence_stores = build_evidence_stores(observations)
    profiles = resolve_all(evidence_stores)

    config = load_config(args.config)

    results = []
    for profile, store in zip(profiles, evidence_stores):
        try:
            projected = project(profile, config)
            validate(projected, config)
            if args.trust_report:
                projected["trust_report"] = summarize(profile, store)
            results.append(projected)
        except ProjectionError as e:
            logger.error(f"Projection failed for candidate {profile.candidate_id}: {e}")
        except ValidationError as e:
            logger.error(f"Validation failed for candidate {profile.candidate_id}: {e}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Candidate Identity Resolution Engine")
    parser.add_argument("--csv", help="Path to recruiter CSV export")
    parser.add_argument("--ats", help="Path to ATS JSON blob")
    parser.add_argument("--github-fixture", help="Path to offline GitHub profile+repos JSON fixture")
    parser.add_argument("--github-user", help="Live GitHub username (used if --github-fixture not given)")
    parser.add_argument("--config", help="Path to runtime output config JSON (omit for default schema)")
    parser.add_argument("--out", help="Path to write output JSON (omit to print to stdout)")
    parser.add_argument("--trust-report", action="store_true",
                         help="Include the bonus verification/trust-report block per candidate (optional, additive)")
    args = parser.parse_args()

    results = run(args)
    output_json = json.dumps(results, indent=2)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(output_json)
        logger.info(f"Wrote {len(results)} candidate profile(s) to {args.out}")
    else:
        print(output_json)


if __name__ == "__main__":
    main()
