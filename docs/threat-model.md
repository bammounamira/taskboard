# TaskBoard threat model

## 1. Data flow diagram

```mermaid
flowchart LR
    subgraph internet [Internet, untrusted]
        client[API client]
        actions[Third-party GitHub Actions]
    end

    subgraph runtime [TaskBoard runtime]
        api([TaskBoard API])
        db[(Tasks DB)]
        logs[(Logs)]
        cfg[(Runtime config: TASKBOARD_API_KEY)]
    end

    subgraph delivery [Delivery chain]
        dev[Developer]
        repo[(GitHub repository)]
        ci([CI runner: GitHub Actions])
    end

    client -->|F1 HTTPS JSON requests| api
    api -->|F2 JSON responses with tasks| client
    api -->|F3 read and write tasks| db
    api -->|F4 log lines| logs
    cfg -->|F5 API key at startup| api
    dev -->|F6 git push code and pull requests| repo
    repo -->|F7 code and workflow on push or PR| ci
    actions -->|F8 action code pinned by SHA| ci
    ci -->|F9 check results and test reports| repo
    ci -.->|F10 deployment, planned session 5| api
```

| Flow | From → To | What moves | Crosses a boundary? |
|------|-----------|------------|---------------------|
| F1 | API client → TaskBoard API | HTTP requests with a JSON body and the `X-API-Key` header | Yes, Internet → runtime |
| F2 | TaskBoard API → API client | JSON responses containing tasks | Yes, runtime → Internet |
| F3 | TaskBoard API → Tasks DB | Tasks created, read, updated and deleted | No |
| F4 | TaskBoard API → Logs | Log lines (requests, errors) | No |
| F5 | Runtime config → TaskBoard API | The expected API key, read from the environment | No |
| F6 | Developer → GitHub repository | Code, commits and pull requests | Yes, developer machine → GitHub |
| F7 | GitHub repository → CI runner | Code and the workflow file, on every push or pull request | No (both in the delivery chain) |
| F8 | Third-party actions → CI runner | Code of `actions/checkout`, `actions/setup-python`, `actions/upload-artifact` | Yes, Internet → delivery chain |
| F9 | CI runner → GitHub repository | Check status, test report artifacts | No |
| F10 | CI runner → TaskBoard API | Deployment of a new version (planned for session 5) | Yes, delivery chain → runtime |

The Tasks DB is still an in-memory dictionary today; it is drawn as a data store because it will become a database.

## 2. Threats

Threats are sorted by risk (L × I), highest first. L = likelihood, I = impact, both on a 1 to 3 scale.

| ID | Element | STRIDE | Threat | L | I | Risk | Response |
|----|---------|--------|--------|---|---|------|----------|
| T1 | F1 Client → API | S | Anyone on the Internet can call every `/tasks` endpoint: there is no authentication, so an anonymous attacker can read, change or delete all tasks. | 3 | 3 | 9 | Mitigate: API key on every /tasks request (Step 4) |
| T2 | TaskBoard API | E | Any caller can update or delete a task created by someone else, and IDs are sequential (1, 2, 3…), so one attacker can delete every task by looping over IDs (OWASP API1:2023, BOLA). | 3 | 3 | 9 | Mitigate: per-owner authorization (planned) |
| T3 | TaskBoard API | D | An attacker sends thousands of `POST /tasks` requests in a loop; the in-memory store grows until the process runs out of memory and the service stops for everyone (OWASP API4:2023). | 3 | 3 | 9 | Mitigate: size limits and rate limiting |
| T4 | F1 Client → API | I | If the API is served over plain HTTP, anyone on the same network (public Wi-Fi, proxy) reads the `X-API-Key` header and the task contents in clear text. | 2 | 3 | 6 | Mitigate: HTTPS only |
| T5 | GitHub repository | I | A developer commits the real `TASKBOARD_API_KEY` or a `.env` file; the repository is public, so anyone browsing it or its history gets the key. | 2 | 3 | 6 | Mitigate: secrets only in environment variables, secret scanning in CI |
| T14 | Runtime config | E | A deployment forgets to set `TASKBOARD_API_KEY`; if a missing key were read as "no authentication needed", every endpoint would be open to anonymous callers without anyone noticing. | 2 | 3 | 6 | Mitigate: fail closed, 503 when no key is configured (Step 4) |
| T6 | API client | S | All clients share a single API key that is never rotated: anyone who obtains it (leak, former team member) is indistinguishable from a legitimate client. | 2 | 3 | 6 | Accept (see section 3) |
| T7 | Logs | R | When a task is deleted, nothing is recorded: nobody can tell who deleted it or when, and a user can deny having done it. | 2 | 2 | 4 | Mitigate: audit log line on delete (bonus 2) |
| T8 | Tasks DB | D | Tasks are kept in memory only: a crash or a restart of the API deletes every task. | 2 | 2 | 4 | Accept (see section 3) |
| T9 | Logs | I | Request headers, including `X-API-Key`, end up in log lines; anyone who can read the logs can reuse the key. | 1 | 3 | 3 | Mitigate: never log headers or the key |
| T10 | F8 Actions → CI runner | T | A third-party action referenced by a movable tag is replaced by malicious code, which then runs in our pipeline with its token. | 1 | 3 | 3 | Mitigate: actions pinned to a commit SHA, updated by Dependabot (done in session 2) |
| T11 | CI runner | E | A compromised step uses the `GITHUB_TOKEN` of the job to push code or change the repository settings. | 1 | 3 | 3 | Mitigate: `permissions: contents: read` and `persist-credentials: false` (done in session 2) |
| T12 | F6 Developer → repository | T | Someone pushes untested or unreviewed code directly to `main`, and it becomes the version that is deployed. | 1 | 3 | 3 | Mitigate: ruleset on `main` with pull request, 1 approval and 4 required checks, empty bypass list (done) |
| T15 | Developer | S | An attacker takes over a developer's GitHub account (phished password) and pushes malicious code under their name. | 1 | 3 | 3 | Mitigate: two-factor authentication on GitHub accounts, and every change still needs an approving review from another team member |
| T13 | TaskBoard API | I | A malformed JSON body makes the API return an error that reveals internal details (stack trace, file paths, library versions). | 2 | 1 | 2 | Accept (see section 3) |

## 3. Accepted risks

- **T6 (shared API key, risk 6):** acceptable while TaskBoard is a single-team prototype with no user accounts; one key is the simplest control that closes T1. To review when user accounts are added: each user then gets their own credential, and keys can be rotated.
- **T8 (tasks lost on restart, risk 4):** TaskBoard stores tasks in memory on purpose at this stage and holds no real data. To review when the database is introduced.
- **T13 (verbose errors, risk 2):** FastAPI answers a malformed body with a 422 that lists the invalid fields, without a stack trace. To check precisely in bonus 3 and before the first deployment (session 5).
