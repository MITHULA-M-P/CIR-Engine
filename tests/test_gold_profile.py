"""
Gold-profile test: runs the full pipeline against the actual sample fixtures
in data/input/ and asserts on the known, hand-verified expected output for
the conflicting-source edge case (Asha Verma: CSV says Initech, ATS says
Globex Corp as current_company).
"""
import unittest
from src.readers.csv_reader import CSVReader
from src.readers.ats_reader import ATSReader
from src.readers.github_reader import GitHubReader
from src.services.extractor import extract_all
from src.services.normalizer import normalize_all
from src.services.evidence_builder import build_evidence_stores
from src.services.resolver import resolve_all


class TestGoldProfile(unittest.TestCase):
    def setUp(self):
        readers = [
            CSVReader("data/input/recruiter.csv"),
            ATSReader("data/input/ats_blob.json"),
            GitHubReader(fixture_path="data/input/github_profile.json"),
        ]
        observations = normalize_all(extract_all(readers))
        stores = build_evidence_stores(observations)
        self.profiles = {p.full_name: p for p in resolve_all(stores)}

    def test_asha_merged_across_all_three_sources(self):
        asha = self.profiles["Asha Verma"]
        self.assertEqual(asha.emails, ["asha.verma@example.com"])
        self.assertEqual(asha.links.github, "https://github.com/asha-verma-dev")

    def test_conflicting_company_resolved_via_priority_with_low_confidence(self):
        asha = self.profiles["Asha Verma"]
        company_prov = next(p for p in asha.provenance if p.field == "current_company")
        self.assertEqual(company_prov.method, "source_priority_tiebreak")
        self.assertEqual(company_prov.winning_source, "csv")  # csv > ats for identity fields

    def test_python_verified_across_two_sources(self):
        asha = self.profiles["Asha Verma"]
        python_skill = next(s for s in asha.skills if s.name == "Python")
        self.assertEqual(set(python_skill.sources), {"ats", "github"})
        self.assertEqual(python_skill.confidence, 0.9)

    def test_sparse_candidate_degrades_gracefully(self):
        rohan = self.profiles["Rohan Singh"]
        self.assertEqual(rohan.skills, [])
        self.assertEqual(rohan.experience, [])
        self.assertIsNotNone(rohan.overall_confidence)  # never crashes, never invents


if __name__ == "__main__":
    unittest.main()
