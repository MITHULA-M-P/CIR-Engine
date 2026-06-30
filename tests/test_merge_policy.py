import unittest
from src.models.observation import Observation
from src.policies import merge_policy


def obs(field, value, source, record_id="r1"):
    o = Observation(field=field, raw_value=value, source=source, source_record_id=record_id)
    return o.with_normalized(value)


class TestMergePolicy(unittest.TestCase):

    def test_majority_agreement_wins(self):
        observations = [
            obs("current_company", "Globex", "csv"),
            obs("current_company", "Globex", "ats"),
            obs("current_company", "Acme", "github"),
        ]
        value, method, sources, winner = merge_policy.resolve_field("current_company", observations)
        self.assertEqual(value, "Globex")
        self.assertEqual(method, "majority_agreement")
        self.assertEqual(sources, ["ats", "csv", "github"])

    def test_genuine_conflict_uses_source_priority(self):
        # CSV says Initech, ATS says Globex -- no majority, identity field ->
        # priority order is csv > ats > github, so CSV should win.
        observations = [
            obs("current_company", "Initech", "csv"),
            obs("current_company", "Globex Corp", "ats"),
        ]
        value, method, sources, winner = merge_policy.resolve_field("current_company", observations)
        self.assertEqual(value, "Initech")
        self.assertEqual(method, "source_priority_tiebreak")
        self.assertEqual(winner, "csv")

    def test_evidence_field_conflict_prefers_github(self):
        # For skill/project evidence fields, GitHub outranks CSV/ATS.
        observations = [
            obs("skill", "Python", "csv"),
            obs("skill", "Java", "github"),
        ]
        value, method, sources, winner = merge_policy.resolve_field("skill", observations)
        self.assertEqual(value, "Java")
        self.assertEqual(method, "source_priority_tiebreak")
        self.assertEqual(winner, "github")

    def test_single_source_only(self):
        observations = [obs("headline", "Backend Engineer", "github")]
        value, method, sources, winner = merge_policy.resolve_field("headline", observations)
        self.assertEqual(value, "Backend Engineer")
        self.assertEqual(method, "single_source_only")

    def test_no_observations_returns_no_value_found(self):
        value, method, sources, winner = merge_policy.resolve_field("phone", [])
        self.assertIsNone(value)
        self.assertEqual(method, "no_value_found")
        self.assertEqual(sources, [])


if __name__ == "__main__":
    unittest.main()
