import unittest
from src.utils.phone_utils import normalize_phone
from src.utils.date_utils import normalize_date_to_yyyymm
from src.utils.skill_mapper import canonicalize_skill


class TestPhoneNormalization(unittest.TestCase):
    def test_plain_10_digit_assumes_default_country(self):
        self.assertEqual(normalize_phone("9876543210"), "+919876543210")

    def test_already_e164(self):
        self.assertEqual(normalize_phone("+919876543210"), "+919876543210")

    def test_garbage_returns_none(self):
        self.assertIsNone(normalize_phone("call me maybe"))

    def test_empty_returns_none(self):
        self.assertIsNone(normalize_phone(""))
        self.assertIsNone(normalize_phone(None))


class TestDateNormalization(unittest.TestCase):
    def test_month_year_text(self):
        self.assertEqual(normalize_date_to_yyyymm("Jan 2024"), "2024-01")

    def test_already_iso(self):
        self.assertEqual(normalize_date_to_yyyymm("2024-01"), "2024-01")

    def test_present_returns_none(self):
        self.assertIsNone(normalize_date_to_yyyymm("Present"))

    def test_garbage_returns_none(self):
        self.assertIsNone(normalize_date_to_yyyymm("a long time ago"))


class TestSkillCanonicalization(unittest.TestCase):
    def test_alias_resolved(self):
        self.assertEqual(canonicalize_skill("js"), "JavaScript")
        self.assertEqual(canonicalize_skill("PY"), "Python")

    def test_unknown_skill_title_cased_not_dropped(self):
        self.assertEqual(canonicalize_skill("graphql federation"), "Graphql Federation")

    def test_none_returns_none(self):
        self.assertIsNone(canonicalize_skill(None))


if __name__ == "__main__":
    unittest.main()
