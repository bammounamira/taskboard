# TaskBoard threat model

## 1. Data flow diagram

### Scope and assumptions

This diagram describes the intended deployed system: an Internet-facing
API, a tasks database, logs and the GitHub delivery chain.

The current application stores tasks in memory. The database, dedicated
application logging and automated deployment shown below are planned
components, not features already implemented.

The current CI checks the code and uploads test reports. It does not
deploy the application yet. No API authentication is implemented yet.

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

    client -->|"F1 HTTPS JSON requests"| api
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
| F1 | API client → TaskBoard API | HTTPS requests with task IDs and JSON bodies containing title, description and status | Yes: Internet → runtime |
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

Threats are sorted by risk (L × I), highest first. L = likelihood, I = impact, both on a 1 to 3 scale.

| ID | Element | STRIDE | Threat | L | I | Risk | Response |
|----|---------|--------|--------|---|---|------|----------|
| T1 | F1 Client → API | S | Anyone on the Internet can call every `/tasks` endpoint: there is no authentication, so an anonymous attacker can read, change or delete all tasks. | 3 | 3 | 9 | Mitigate: API key on every /tasks request (Step 4) |
| T2 | TaskBoard API | E | Any caller can update or delete a task created by someone else, and IDs are sequential (1, 2, 3…), so one attacker can delete every task by looping over IDs (OWASP API1:2023, BOLA). | 3 | 3 | 9 | Mitigate: per-owner authorization (planned) |
| T3 | TaskBoard API | D | An attacker sends thousands of `POST /tasks` requests in a loop; the in-memory store grows until the process runs out of memory and the service stops for everyone (OWASP API4:2023). | 3 | 3 | 9 | Mitigate: size limits and rate limiting |
| T4 | F1 / F2 Client ↔ API | I | If the API is served over plain HTTP, anyone on the same network (public Wi-Fi, proxy) reads the `X-API-Key` header and the task contents in clear text. | 2 | 3 | 6 | Mitigate: HTTPS only |
| T5 | GitHub repository | I | A developer commits the real `TASKBOARD_API_KEY` or a `.env` file; the repository is public, so anyone browsing it or its history gets the key. | 2 | 3 | 6 | Mitigate: secrets only in environment variables, secret scanning in CI |
| T14 | TaskBoard API | E | A deployment forgets to set `TASKBOARD_API_KEY`; if a missing key were read as "no authentication needed", every endpoint would be open to anonymous callers without anyone noticing. | 2 | 3 | 6 | Mitigate: fail closed, 503 when no key is configured (Step 4) |
| T6 | API client | S | All clients share a single API key that is never rotated: anyone who obtains it (leak, former team member) is indistinguishable from a legitimate client. | 2 | 3 | 6 | Accept (see section 3) |
| T7 | Application logs | R | When a task is deleted, nothing is recorded: nobody can tell who deleted it or when, and a user can deny having done it. | 2 | 2 | 4 | Mitigate: audit log line on delete (bonus 2) |
| T8 | Tasks database | D | Tasks are kept in memory only: a crash or a restart of the API deletes every task. | 2 | 2 | 4 | Accept (see section 3) |
| T9 | F5 API → Application logs | I | Request headers, including `X-API-Key`, end up in log lines; anyone who can read the logs can reuse the key. | 1 | 3 | 3 | Mitigate: never log headers or the key |
| T10 | F7 Repository → GitHub Actions runner | T | The workflow delivered by F7 runs third-party actions; if one is referenced by a movable tag, its owner or an attacker can replace it with malicious code that then runs in our pipeline with its token. | 1 | 3 | 3 | Mitigate: actions pinned to a commit SHA, updated by Dependabot (done in session 2) |
| T11 | GitHub Actions runner | E | A compromised step uses the `GITHUB_TOKEN` of the job to push code or change the repository settings. | 1 | 3 | 3 | Mitigate: `permissions: contents: read` and `persist-credentials: false` (done in session 2) |
| T12 | F6 Developer → GitHub repository | T | Someone pushes untested or unreviewed code directly to `main`, and it becomes the version that is deployed. | 1 | 3 | 3 | Mitigate: ruleset on `main` with pull request, 1 approval and 4 required checks, empty bypass list (done) |
| T15 | Developer | S | An attacker takes over a developer's GitHub account (phished password) and pushes malicious code under their name. | 1 | 3 | 3 | Mitigate: two-factor authentication on GitHub accounts, and every change still needs an approving review from another team member |
| T13 | F2 API → Client | I | A malformed JSON body makes the API return an error that reveals internal details (stack trace, file paths, library versions). | 2 | 1 | 2 | Accept (see section 3) |

## 3. Accepted risks

- **T6 (shared API key, risk 6):** acceptable while TaskBoard is a single-team prototype with no user accounts; one key is the simplest control that closes T1. To review when user accounts are added: each user then gets their own credential, and keys can be rotated.
- **T8 (tasks lost on restart, risk 4):** TaskBoard stores tasks in memory on purpose at this stage and holds no real data. To review when the database is introduced.
- **T13 (verbose errors, risk 2):** FastAPI answers a malformed body with a 422 that lists the invalid fields, without a stack trace. To check precisely in bonus 3 and before the first deployment (session 5).
