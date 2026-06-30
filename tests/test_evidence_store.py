"""
Tests for the CandidateEvidenceStore / evidence_builder / verification_summary
trio added in the evidence-store refactor.
"""
import unittest
from src.readers.csv_reader import CSVReader
from src.readers.ats_reader import ATSReader
from src.readers.github_reader import GitHubReader
from src.services.extractor import extract_all
from src.services.normalizer import normalize_all
from src.services.evidence_builder import build_evidence_stores
from src.services.resolver import resolve_all
from src.analyzers.verification_summary import summarize


class TestEvidenceStore(unittest.TestCase):
    def setUp(self):
        readers = [
            CSVReader("data/input/recruiter.csv"),
            ATSReader("data/input/ats_blob.json"),
            GitHubReader(fixture_path="data/input/github_profile.json"),
        ]
        observations = normalize_all(extract_all(readers))
        self.stores = {s.candidate_key: s for s in build_evidence_stores(observations)}
        profiles = resolve_all(build_evidence_stores(observations))
        self.profiles = {p.full_name: p for p in profiles}

    def test_store_groups_skill_observations_by_value(self):
        asha_store = next(s for s in self.stores.values() if "asha.verma@example.com" in s.candidate_key)
        self.assertIn("Python", asha_store.skills)
        self.assertEqual(set(asha_store.sources_for_skill("Python")), {"ats", "github"})

    def test_store_groups_project_observations_from_github(self):
        asha_store = next(s for s in self.stores.values() if "asha.verma@example.com" in s.candidate_key)
        self.assertIn("kafka-event-pipeline", asha_store.projects)
        self.assertEqual(asha_store.sources_for_project("kafka-event-pipeline"), ["github"])

    def test_verification_summary_reads_same_store_resolver_used(self):
        asha_store = next(s for s in self.stores.values() if "asha.verma@example.com" in s.candidate_key)
        asha_profile = self.profiles["Asha Verma"]
        report = summarize(asha_profile, asha_store)

        verified_names = {s["name"] for s in report["verified_skills"]}
        self.assertIn("Python", verified_names)  # ats + github both report Python

        single_source_names = {s["name"] for s in report["single_source_skills"]}
        self.assertIn("Kafka", single_source_names)  # only ATS lists Kafka as a skill

        github_only_names = set(report["additional_skills_from_github_only"])
        self.assertIn("Go", github_only_names)  # only seen in github fixture

        conflict_fields = {c["field"] for c in report["unresolved_conflicts"]}
        self.assertIn("current_company", conflict_fields)


if __name__ == "__main__":
    unittest.main()
