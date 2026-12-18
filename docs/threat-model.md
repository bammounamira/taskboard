# TaskBoard threat model

## 1. Data flow diagram

### Scope and assumptions

This diagram describes the intended deployed system: an Internet-facing
API, a tasks database, logs and the GitHub delivery chain.

The current application stores tasks in memory. The database, dedicated
application logging and automated deployment shown below are planned
components, not features already implemented.

The current CI checks the code and uploads test reports. It does not
deploy the application yet. Every `/tasks` request now requires an API key
in the `X-API-Key` header; `/health` stays public.

```mermaid
flowchart TB
    subgraph internet ["Internet — untrusted"]
        client["API client"]
    end

    subgraph runtime ["TaskBoard runtime"]
        api(["TaskBoard API"])
        db[("Tasks database — planned")]
        logs[("Application logs — planned")]
    end

    subgraph delivery ["Delivery chain"]
        dev["Developer"]
        repo[("GitHub repository")]
        ci(["GitHub Actions runner"])
    end

    client -->|"F1 HTTPS JSON requests with X-API-Key"| api
    api -->|"F2 HTTPS JSON responses"| client
    api -->|"F3 Task queries and writes"| db
    db -->|"F4 Stored tasks and query results"| api
    api -->|"F5 Application and audit log lines"| logs
    dev -->|"F6 Code and workflow changes via commits and PRs"| repo
    repo -->|"F7 Source code and workflow definitions"| ci
    ci -->|"F8 Check results and test report artifacts"| repo
    ci -->|"F9 Deployment of application code — planned"| api
```

### Data flows

| Flow | From → To | What moves | Crosses a boundary? |
| --- | --- | --- | --- |
| F1 | API client → TaskBoard API | HTTPS requests with the `X-API-Key` header, task IDs and JSON bodies containing title, description and status | Yes: Internet → runtime |
| F2 | TaskBoard API → API client | Task data, HTTP status codes and error responses | Yes: runtime → Internet |
| F3 | TaskBoard API → Tasks database | Queries and task creation, update or deletion operations; planned database integration | No: within runtime |
| F4 | Tasks database → TaskBoard API | Stored tasks and query results; planned database integration | No: within runtime |
| F5 | TaskBoard API → Application logs | Application events and audit records; planned logging integration | No: within runtime |
| F6 | Developer → GitHub repository | Application code, tests, documentation and workflow changes through commits and pull requests | No: within delivery chain |
| F7 | GitHub repository → GitHub Actions runner | Source code and workflow instructions executed by CI | No: within delivery chain |
| F8 | GitHub Actions runner → GitHub repository | Lint and test results, coverage results and JUnit report artifacts | No: within delivery chain |
| F9 | GitHub Actions runner → TaskBoard API | Deployment of application code; planned, not implemented in the current workflow | Yes: delivery chain → runtime |

### Trust boundaries

- Internet clients are untrusted. Their inputs must be checked by the API.
- Runtime components are grouped in one zone for this initial model.
  Being in the same zone does not automatically grant unrestricted access.
- The delivery chain is a separate zone because changes to code or workflows
  can change what CI executes and, later, what is deployed.
- F6, F7 and F8 remain security-sensitive even though they stay within one
  zone: repository permissions, reviews and runner isolation still matter.

## 2. Threats

Threats are sorted by risk (L × I), highest first.
L = likelihood and I = impact, both on a 1 to 3 scale.

T1 to T5 are the five threats selected for security requirements.
Several threats have a score of 6; we keep the table order to choose
between them.

Controls marked as planned are not implemented yet.
The L, I and risk scores describe each threat before its protections
were added. The API key check required by SR-1 is now implemented: it
mitigates T1 and T14, and its tests run in CI on every pull request.

| ID | Element | STRIDE | Threat | L | I | Risk | Response |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | TaskBoard API, receiving F1 | S | Anyone on the Internet can call every `/tasks` endpoint: there is no authentication, so an anonymous attacker can read, change or delete all tasks. | 3 | 3 | 9 | Mitigate: [SR-1](security-requirements.md#sr-1--authenticate-every-tasks-request), implemented and verified by `tests/test_auth.py` in CI |
| T2 | TaskBoard API | E | Any caller can update or delete a task created by someone else, and IDs are sequential, so an attacker can delete every task by looping over IDs. | 3 | 3 | 9 | Mitigate: [SR-2](security-requirements.md#sr-2--check-task-ownership), planned with individual accounts |
| T3 | TaskBoard API | D | An attacker sends thousands of `POST /tasks` requests in a loop; the in-memory store grows until the process runs out of memory and the service stops for everyone. | 3 | 3 | 9 | Mitigate: [SR-3](security-requirements.md#sr-3--limit-task-creation-and-input-sizes); size limits verified by `tests/test_limits.py`, rate limit planned before public exposure |
| T17 | TaskBoard API, receiving F1 | E | A debug endpoint passes user input to a shell command (`shell=True`) or to `eval`, so anyone who can call it runs commands or Python code on the server (found by Bandit in session 4: B602, B307). | 3 | 3 | 9 | Eliminate: `/debug/ping` and `/debug/calc` removed; SAST gate (Bandit) required on every pull request |
| T4 | F1 / F2 Client ↔ API | I | If the API is served over plain HTTP, an attacker on the same network can read task contents and, once authentication is added, the `X-API-Key` header. | 2 | 3 | 6 | Mitigate: [SR-4](security-requirements.md#sr-4--protect-api-traffic-with-https), planned during deployment |
| T5 | GitHub repository | I | A developer commits a real `TASKBOARD_API_KEY` or a `.env` file containing it; anyone browsing the public repository or its history can recover the key. | 2 | 3 | 6 | Mitigate: [SR-5](security-requirements.md#sr-5--keep-real-api-keys-out-of-git), planned before deployment |
| T14 | TaskBoard API | E | A deployment forgets to set `TASKBOARD_API_KEY`; if the API treats a missing key as disabling authentication, anonymous callers can access every tasks endpoint. | 2 | 3 | 6 | Mitigate: [SR-1](security-requirements.md#sr-1--authenticate-every-tasks-request), fail closed (503), verified by `test_fails_closed_without_configured_key` |
| T16 | TaskBoard API | T | A third-party Python package we install has a known vulnerability, or a package is added but never used, and becomes the way into the API (found by pip-audit in session 4: jinja2 3.1.2). | 2 | 3 | 6 | Mitigate: unused jinja2 removed; SCA gate (pip-audit) required on every pull request; Dependabot pip updates |
| T6 | API client | S | All clients share a single API key; anyone who obtains it through a leak or after leaving the team can impersonate a legitimate client until the key is rotated. | 2 | 3 | 6 | Accept temporarily: see section 3 |
| T7 | Application logs | R | When a task is deleted, nothing is recorded, so a caller can deny the deletion and the team cannot establish when it happened. | 2 | 2 | 4 | Mitigate: add an audit log line on deletion, planned in bonus 2 |
| T8 | Tasks database | D | Tasks are kept in memory only, so a crash or restart of the API makes all stored tasks unavailable. | 2 | 2 | 4 | Accept temporarily: see section 3 |
| T9 | F5 API → Application logs | I | If request headers are written to logs, anyone with log access can read and reuse the `X-API-Key` value. | 1 | 3 | 3 | Mitigate: exclude API keys and authentication headers from application logs when logging is implemented |
| T10 | F7 Repository → GitHub Actions runner | T | If a workflow references a third-party action by a movable tag, its owner or an attacker can replace it with malicious code that runs in the pipeline with the job token. | 1 | 3 | 3 | Mitigate: actions pinned to commit SHAs and updated by Dependabot, implemented in session 2 |
| T11 | GitHub Actions runner | E | A compromised CI step attempts to use the job's `GITHUB_TOKEN` to write unauthorized changes to the repository. | 1 | 3 | 3 | Mitigate: restrict the token with `permissions: contents: read` and disable persisted checkout credentials with `persist-credentials: false`, implemented in session 2 |
| T12 | F6 Developer → GitHub repository | T | Someone pushes untested or unreviewed code directly to `main`, allowing an unsafe change to become part of a future deployment. | 1 | 3 | 3 | Mitigate: main ruleset requiring a pull request, one approval and four required checks, with an empty bypass list |
| T15 | Developer | S | An attacker takes over a developer's GitHub account and submits malicious code under their name. | 1 | 3 | 3 | Mitigate: enable two-factor authentication on both accounts and retain approval by another team member; account settings still need manual verification |
| T13 | F2 API → Client | I | An attacker sends malformed JSON to trigger an error response and attempts to recover internal paths, stack traces or other implementation details. | 2 | 1 | 2 | Accept temporarily: see section 3 |

## 3. Accepted risks

- **T6 — Shared API key, risk 6:** acceptable temporarily for a
  single-team prototype with no individual user accounts.
  The shared API key, now required on every `/tasks` request, blocks
  anonymous access, but it does not identify individual users.
  Review this decision when accounts are introduced or team membership
  changes. Rotate the key immediately if it is suspected to be exposed.

- **T8 — Tasks lost on restart, risk 4:** acceptable while the
  application intentionally stores demonstration data in memory
  and holds no real user data.
  Review this decision when database integration starts or before
  storing data that must survive a restart.

- **T13 — Error information disclosure, risk 2:** accepted temporarily
  because normal FastAPI validation responses describe invalid fields
  rather than exposing a server stack trace.
  The exact malformed-JSON response still needs verification in
  bonus 3 and before the first deployment.
  Revisit immediately if that check reveals internal details.

## 4. Review

- **Does the diagram still match the code on `main`?** Yes, after an update:
  flow F1 now shows that every request carries the `X-API-Key` header, and
  the scope section states that `/tasks` requires an API key while `/health`
  stays public.
- **Did we cover every STRIDE letter and every element?** Yes. All six letters
  appear (S: T1, T6, T15; T: T10, T12; R: T7; I: T4, T5, T9, T13; D: T3, T8;
  E: T2, T11, T14), and each of the 7 elements of the diagram has at least one
  threat.
- **Is every threat with a risk of 6 or more handled?** Yes. T1 and T14 are
  mitigated by SR-1 and tested; T2, T3, T4 and T5 have requirements SR-2 to
  SR-5, planned for later sessions; T6 is accepted with a reason and a review
  condition (section 3).
- **Is at least one mitigation verified by a test that runs in CI?** Yes. SR-1
  is verified by the 5 tests of `tests/test_auth.py`, run on every pull
  request. A temporary fail-open commit made
  `test_fails_closed_without_configured_key` fail (`assert 200 == 503`) on
  Python 3.11, 3.12 and 3.13, which proves the gate; it was then reverted.
- **What would make us update this model?** Adding user accounts (new data and
  roles; T2 and T6 become urgent), and adding the deployment step in session 5
  (flow F9 becomes real, with deployment secrets and a production environment).
- **Which threat did one of us find that the other had missed?**
  Guillaume added T15 (takeover of a developer account), which Amira had not considered.

### Note on T10 and Dependabot

Dependabot opened pull requests that moved the pinned actions to v7, and
they passed the four required checks before being merged. This shows that
actions pinned by commit SHA are still kept up to date. It does not test
what happens if an action is compromised: T10 is mitigated by pinning and
review, but no test verifies it.
