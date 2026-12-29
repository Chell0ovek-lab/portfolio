# Peleng · Why did the feed return nothing?

A local-first tool for sorting work opportunities. This small, runnable slice reproduces a product problem: a perfectly good engineering opening can disappear because its headline starts with “Remote”, while a sales opening can slip through because it mentions a frontend team.

**Try it:** from this directory, run `python3 -B demo.py`. It evaluates six fictional listings against two profiles and prints what each profile sees. No accounts, packages, downloads or live data are needed.

| Invented headline | Frontend profile | Game QA profile |
| --- | --- | --- |
| Remote &#124; Senior Front-end Developer | Keep | Skip |
| Sales Manager &#124; Frontend Developer team | Skip | Skip |
| QA Tester (Games) | Skip | Keep |
| QA Tester (Business Web Apps) | Skip | Skip |

### The product decision

The original tool was built around design work. Adding a second profile exposed a faulty assumption: changing the profile in the interface was not enough if collection and matching still used design-specific rules. A blank list also gave no clue whether the source was empty, the records were stale, or the filter had rejected them.

I used the application with a different profile, reported the empty feed and defined what that profile needed. I worked with AI coding assistants to iterate on profile-aware matching. A live check then confirmed that a listing reached the new profile. The full project separates match decisions by profile and shows aggregate reasons for rejection. The first retained listing after the fix proved that records were getting through; it did **not** prove that the listing was a good recommendation.

### What to inspect

- [Matcher](role_match.py): normalizes role names and common variations, then analyzes the part of the title that names the opening. It removes an employer prefix only when the listing separately names the same employer.
- [Demo](demo.py): runs the same input twice with different interests. An ambiguous “Help wanted” falls back to the first explicit hiring clause; a specific sales title cannot be overturned by mentions in its body.
- [Regression tests](test_role_match.py): run `python3 -B -m unittest -v`. The negative cases matter just as much as the expected hits.

**Trade-off:** this is a conservative, deterministic matcher, not a semantic model. An unfamiliar synonym can be missed; a match says nothing about pay, eligibility or seniority. Keeping the logic offline makes false positives easy to reproduce and compare.

**Scope:** the matching functions come from Peleng. The public extraction receives an in-memory role list in place of the application's saved-profile adapter. The demo and tests use constructed examples. Source connectors, live listings, user records and deployment code are not part of this sample.
