# Tests

    python3 -m unittest discover -s tests

Same Page is instructions, so two kinds of test are needed.

**Code tests** check the schema, the validator and that every distributed copy matches the source.

**Recorded runs** check what an assistant does with the instructions. Each folder in `runs/` holds the
user's message (`request.md`), the setup (`run.json`), the assistant's exact reply (`reply.txt`) and
every page it opened (`requests.log`). `fixtures/` holds the saved sites, which are invented, and the
expected results for scenarios A, B and C.

The tests check the recordings and do not call a model. **Record again after any change to
`skills/same-page/`:**

1. `python3 tests/record.py prepare NAME FOLDER` makes a clean folder with the skill, the saved site and
   `TASK.md`. It holds no expected results.
2. Give a fresh assistant only that folder and ask it to follow `TASK.md`.
3. `python3 tests/record.py collect NAME FOLDER` copies back the reply and the request log.

Do not tell the assistant what the test expects. Do not edit a reply.

What is compared: page coverage and status, every finding, result, external check, link and PDF value,
with their quotes, scopes, severities and reason codes. Free text may differ. `checked_urls` is checked
by rule, not by exact list, because which extra pages count as "checked for this requirement" is a
judgment.
