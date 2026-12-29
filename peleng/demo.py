"""Run the portfolio demo on invented headlines; no I/O beyond stdout."""
from role_match import confirmed_role

# These are fictional personas and listings, not exported application records.
PROFILES = {
    "web": [("Frontend", ["frontend developer"])],
    "games": [("Game QA", ["game tester"])],
}

SAMPLE = [
    ("Remote | Senior Front-end Developer", "", ""),
    ("Sales Manager | Frontend Developer team", "", ""),
    ("QA Tester (Games)", "", ""),
    ("QA Tester (Business Web Apps)", "", ""),
    ("Help wanted", "Looking for a game tester to work on a prototype.", ""),
    ("Example Studio | Junior Frontend Developer", "", "Example Studio"),
]


def run():
    for profile, roles in PROFILES.items():
        print(f"Profile: {profile}")
        matches = 0
        for title, body, company in SAMPLE:
            result = confirmed_role(title, body, roles, company)
            matches += bool(result)
            print(f"  {result or 'skip':<10} | {title}")
        print(f"  Kept {matches} of {len(SAMPLE)} fictional listings.\n")


if __name__ == "__main__":
    run()
