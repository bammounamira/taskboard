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
| F6 | pip-audit | PYSEC-2026-1471, PYSEC-2026-1472, PYSEC-2026-1473, PYSEC-2026-1474, PYSEC-2026-1475 | requirements.txt (jinja2==3.1.2) | Medium (PYSEC-2026-1473: CVSS 5.4) | Fix (remove) | Five known vulnerabilities in jinja2 3.1.2, fixed between 3.1.3 and 3.1.6. `grep -rn jinja2 app/` finds nothing: the package is not used anywhere, it was only added for an HTML export planned next sprint. An unused dependency is pure risk, so it is removed rather than upgraded. If the export is built later, it will add a current version, checked by pip-audit and kept up to date by Dependabot. | fix(deps) commit on PR #18 |
| F7 | gitleaks | taskboard-token (custom rule in `.gitleaks.toml`) | app/routers/debug.py:10, commit a9718fe (Git history only) | n/a | Accept | Fake `ADMIN_TOKEN` planted for the lab, never valid anywhere. It was removed from the code in the Bandit fix, but it stays in commit a9718fe. gitleaks with its default rules did not report it (run #44: 5 commits scanned, "no leaks found"): a false negative, probably because the generic rule ignores values containing common words such as "admin". We added a rule for our own `tb_<scope>_<random>` token format; gitleaks then found it (run #49: "leaks found: 1"). A real token would first have been revoked and replaced. Only this fingerprint is listed in `.gitleaksignore`, so any new secret is still reported. | ci(security) and chore(security) commits on PR #18 |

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
- **What can an attacker do with one of the jinja2 vulnerabilities, and when
  would TaskBoard be exposed?** PYSEC-2026-1473 (CVE-2024-22195,
  GHSA-h5c8-rqwp-cp95, CVSS 5.4) is an HTML attribute injection in the
  `xmlattr` filter: it accepts attribute keys that contain spaces, so an
  attacker can inject extra HTML attributes and reach cross-site scripting.
  TaskBoard would only be exposed if it rendered HTML with Jinja2, passed
  attribute keys chosen by users to `xmlattr`, and showed the result to other
  users. TaskBoard does not use Jinja2 at all, so it is not exposed today, but
  an unused vulnerable package could become exposed the day someone starts
  using it. Source: https://osv.dev/vulnerability/PYSEC-2026-1473
- **Why does the history scan find the token while the files scan does not?**
  The files scan only reads the files as they are now, and the token was
  deleted from `app/routers/debug.py` in the Bandit fix. The history scan reads
  every commit, and commit a9718fe still contains the line with the token: Git
  keeps every version of every file.
- **Who can read that commit today?** Anyone who can see the repository. It is
  public, so that means anyone on the Internet, plus every existing clone and
  fork, which keep their own copy of the history even if we rewrite ours.
- **If the token were real, why would deleting the line, or even rewriting the
  history, not be enough?** Because we cannot know who already copied it:
  clones, forks, caches and automated bots that scan GitHub for secrets within
  minutes of a push. The token must be treated as known by attackers, so it
  must be revoked and replaced by a new one, stored outside the code (for
  example in an environment variable). Cleaning the history comes after that.
- **Would GitHub secret scanning have recognised `tb_admin_...`?** Probably
  not: GitHub mainly detects formats from known providers (AWS, Stripe, GitHub
  tokens...), and `tb_admin_` is a format we invented. gitleaks did not
  recognise it either with its default rules: we had to add a custom rule for
  our token format. A scanner only finds what it has rules for, so each tool
  has blind spots, and several layers (code review, gitleaks with rules for our
  own formats, GitHub push protection) catch more than any single one.

## Limits

- **Which of our threats did the scanners find, and which could they never
  find?** gitleaks found an instance of T5 (a secret committed to the
  repository) in the Git history, but only after we added a rule for our
  token format. The other findings were not in our threat
  table (see below). The scanners could never find T2, a user reading or
  deleting someone else's task: the code that would allow it is syntactically
  correct, and only a person who knows the business rule ("a task belongs to
  its owner") can see that a check is missing. The same goes for T6 (one
  shared API key), T8 (tasks lost on restart) and every design decision:
  scanners look for known dangerous patterns and known vulnerable versions,
  not for missing rules.
- **Did a scanner find something our threat model had missed?** Yes, two
  things, now added to `docs/threat-model.md`: T17, command and code
  injection through the debug endpoints (Bandit: B602, B307), and T16, a
  vulnerable or unused third-party Python package (pip-audit: jinja2 3.1.2).
- **How many findings were false positives?** One out of seven: B324 (MD5
  used only as a cache key), made explicit in the code with
  `usedforsecurity=False`. The 31 B101 findings in `tests/` are expected in
  pytest and were excluded by scanning only `app/`. More worrying, we saw
  false negatives: with its default rules, gitleaks reported neither the
  planted `ADMIN_TOKEN` nor a second fake token (`tb_support_...`) in the
  throwaway pull request, probably because its generic rule ignores values
  that contain common words such as "admin" or "support". A green secrets
  gate therefore does not prove there is no secret: we fixed it with a custom
  rule for our own token format. A gate full of false
  positives would train the team to ignore it, or to silence findings with
  bare `# nosec`, and real problems would then go through unnoticed.
- **What would make us change the SAST thresholds (`-ll -ii`)?** B105 (the
  hardcoded token) was only low severity, so the `-ll` gate would not have
  stopped it. If secrets in code kept slipping past gitleaks, we would also
  fail on low-severity findings for specific rules such as B105. On the other
  hand, if medium-confidence findings produced many false positives, we would
  raise the threshold to high confidence (`-iii`) rather than let the team
  stop trusting the gate.
