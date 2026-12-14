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

To be completed in Step 2 using STRIDE.

## 3. Accepted risks

To be completed in Step 2. Each accepted risk must include a reason
and a condition or date for reviewing it again.