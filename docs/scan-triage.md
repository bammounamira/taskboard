# Scan triage

Findings from the session 4 scans of the `feature/debug-tools` pull request.
Decisions: **Fix** (code changed or feature removed), **False positive**
(pattern present but not dangerous here, made explicit in the code),
**Accept** (real but low risk for now, with a reason and a review date).

| ID | Tool | Rule | Location | Severity / confidence | Decision | Reason | Fixed in |
|----|------|------|----------|-----------------------|----------|--------|----------|
| F1 | Bandit | B602 | app/routers/debug.py:17 | High / High | Fix (eliminate) | `/debug/ping?host=example.com;cat /etc/passwd` would run `cat /etc/passwd` on the server: the user input goes straight into a shell command. A list of arguments without a shell would stop the injection, but a public API has no reason to run commands on its server at all, so the endpoint is removed. | fix(security) commit on PR #18 |
| F2 | Bandit | B404 | app/routers/debug.py:4 | Low / High | Fix | Only a warning that `subprocess` is imported. It disappears with F1: once `/debug/ping` is removed, the import is no longer needed. | fix(security) commit on PR #18 |
| F3 | Bandit | B307 | app/routers/debug.py:25 | Medium / High | Fix (eliminate) | `eval` runs any Python expression, so `/debug/calc?expression=__import__('os').system('id')` gives remote code execution. A calculator is not a TaskBoard feature: the endpoint is removed. | fix(security) commit on PR #18 |
| F4 | Bandit | B324 | app/routers/debug.py:31 | High / High | False positive | MD5 is only used as a cache key (ETag) for the front end. It protects no password, signature or secret, so its weakness does not matter here. Made explicit in the code with `hashlib.md5(..., usedforsecurity=False)` instead of silencing Bandit; no `# nosec`. | fix(security) commit on PR #18 |
| F5 | Bandit | B105 | app/routers/debug.py:10 | Low / Medium | Fix (eliminate) | A secret must never be in the code: like `TASKBOARD_API_KEY` in session 3, it belongs in an environment variable. A public endpoint telling anyone whether a token is the admin one also helps an attacker guess it. The token and `/debug/admin` are removed. The token is still in the Git history: see Step 4. | fix(security) commit on PR #18 |

The remaining `/debug/etag` endpoint now requires the API key, like `/tasks`
(covered by `tests/test_debug.py`).

## Answers

- **Why is B101 (`assert`) a problem in application code but normal in tests?**
  Python removes `assert` statements when it runs with optimisation (`python -O`),
  so a security check written as an `assert` silently disappears in production,
  whereas pytest relies on `assert` to report test failures and tests never run
  in optimised mode. From now on only `app/` is scanned.
- **With the `-ll` threshold, would the CI gate have stopped the hardcoded
  token (B105)?** No. B105 is reported with low severity, and `-ll` only fails on
  medium severity or higher, so the gate would have let the token through.
  A secret scanner such as gitleaks, which looks for secrets in the files and in
  the whole Git history, is better placed to catch it (Step 4).
