"""Offline regression tests for the public extraction; all cases are invented."""
import unittest

from role_match import confirmed_role


WEB = [("Frontend", ["frontend developer"])]
GAMES = [("Game QA", ["game tester"])]
SUPPORT = [("Support", ["russian speaking support"])]


class RoleMatchTests(unittest.TestCase):
    def test_frontend_variants(self):
        for title in ("Remote | Senior Front-end Developer", "Developer, Front-End"):
            with self.subTest(title=title):
                self.assertEqual(confirmed_role(title, "", WEB), "Frontend")

    def test_sales_team_is_not_the_job(self):
        self.assertEqual(confirmed_role(
            "Sales Manager | Frontend Developer team", "", WEB), "")

    def test_incidental_description_does_not_override_specific_title(self):
        self.assertEqual(confirmed_role(
            "Account Executive", "We are hiring a frontend developer.", WEB), "")

    def test_employer_prefix_needs_evidence(self):
        title = "Example Studio | Junior Frontend Developer"
        self.assertEqual(confirmed_role(title, "", WEB, "Example Studio"), "Frontend")
        self.assertEqual(confirmed_role(title, "", WEB, "Other Studio"), "")

    def test_game_and_non_game_qa_differ(self):
        self.assertEqual(confirmed_role("QA Tester (Games)", "", GAMES), "Game QA")
        self.assertEqual(confirmed_role("QA Tester (Business Web Apps)", "", GAMES), "")

    def test_explicit_hiring_clause_for_generic_headline(self):
        self.assertEqual(confirmed_role("Help wanted", "Looking for a game tester.", GAMES),
                         "Game QA")
        self.assertEqual(confirmed_role("Help wanted", "Our game tester left.", GAMES), "")

    def test_language_specific_support(self):
        self.assertEqual(confirmed_role(
            "Russian-speaking Customer Support Agent", "", SUPPORT), "Support")
        # Use a specific label to avoid the generic role name being an alias.
        specific = [("Russian-language service", ["russian speaking support"])]
        self.assertEqual(confirmed_role(
            "Customer Support Specialist (French Speaking)", "", specific), "")

    def test_two_profiles_can_decide_differently(self):
        title = "Remote | Senior Frontend Developer"
        self.assertEqual(confirmed_role(title, "", WEB), "Frontend")
        self.assertEqual(confirmed_role(title, "", GAMES), "")

    def test_missing_roles_no_matches(self):
        self.assertEqual(confirmed_role("Frontend Developer", "", []), "")


if __name__ == "__main__":
    unittest.main()
