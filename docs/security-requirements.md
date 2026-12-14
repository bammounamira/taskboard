# TaskBoard security requirements

These requirements cover T1 to T5, the first five threats in our
risk-sorted table. Other threats have the same score of 6; we keep
the table order to choose between them.

Only SR-1 is planned for implementation in Step 4.
The other requirements describe controls to add later.

## SR-1 · Authenticate every tasks request

- Threat: T1 (spoofing, risk 9). Also addresses T14 (fail-open configuration).
- Requirement: Every request to `/tasks` and `/tasks/{task_id}` must
  require a valid `X-API-Key` header. A missing or incorrect key returns
  401 with `WWW-Authenticate: ApiKey`. If `TASKBOARD_API_KEY` is missing
  or empty on the server, requests return 503, even if a header is sent.
  A valid key allows normal endpoint behaviour. `/health` remains public.
- ASVS 5.0: V6 Authentication; V13 Configuration.
- Verified by: `tests/test_auth.py`, 5 tests run in CI on every pull
  request: missing key, wrong key, valid key, public `/health`, and
  fail closed (503) when `TASKBOARD_API_KEY` is not configured.
- Abuse story: As an anonymous attacker, I send `GET /tasks` without
  a key so that I can read all tasks. Expected result: 401 and no task data.

## SR-2 · Check task ownership

- Threat: T2 (elevation of privilege, risk 9).
- Requirement: When individual user accounts are introduced, each task
  must have an owner linked to the authenticated user. Reading,
  updating or deleting another user's task must return 403 without
  exposing or changing the task. Task lists must contain only tasks
  the caller is allowed to see.
- ASVS 5.0: V8 Authorization.
- Verified by: not yet. Planned when individual accounts are introduced.
  Tests will create two users and check that user B cannot read,
  modify or delete user A's task.
- Abuse story: As an authenticated user, I send a DELETE request using
  another user's task ID so that I can remove their work.
  Expected result: 403 and the task remains unchanged.

## SR-3 · Limit task creation and input sizes

- Threat: T3 (denial of service, risk 9).
- Requirement: Task titles must contain at most 200 characters and
  descriptions at most 2,000 characters, on creation and update.
  Longer values return 422 without changing stored tasks.
  Task creation must also be limited to 100 POST requests per API key
  in a 60-second window. Further requests return 429 without creating
  additional tasks.
- ASVS 5.0: V2 Validation and Business Logic; V4 API and Web Service.
- Verified by: field size limits by `tests/test_limits.py` (100,000-character
  title on create and update, 100,000-character description: 422, nothing
  stored or changed). Creation rate limit not yet: planned before exposing
  the API publicly, with a test that exceeds the limit using a controlled clock.
- Abuse story: As a caller with a valid key, I send many creation
  requests with huge descriptions so that I can exhaust server memory.
  Expected result: oversized fields return 422 and requests above
  the creation limit return 429.

## SR-4 · Protect API traffic with HTTPS

- Threat: T4 (information disclosure, risk 6).
- Requirement: In the deployed environment, task requests must use HTTPS
  with a valid certificate. Plain HTTP must not serve task data.
  Clients must send API keys only over HTTPS.
- ASVS 5.0: V4 API and Web Service; V13 Configuration.
- Verified by: not yet. Planned during deployment: inspect the TLS
  configuration, validate the certificate, and check that an HTTP
  request to `/tasks` does not return task data.
- Abuse story: As an attacker on the same network, I capture traffic
  so that I can read an API key or task contents.
  Expected result: HTTPS encrypts the headers and response body.

## SR-5 · Keep real API keys out of Git

- Threat: T5 (information disclosure, risk 6).
- Requirement: Real API keys must be supplied through the runtime
  environment and must not appear in tracked files, Git history,
  test reports or CI logs. `.env` must be ignored.
  `.env.example` contains placeholders only, and tests use a fake key.
  A secret scan must block merging if it detects a credential.
- ASVS 5.0: V13 Configuration.
- Verified by: not yet. Manual review of tracked files and Git history
  is planned before deployment. A CI secret scan is also planned;
  a synthetic test credential will be used to check that it blocks merging.
- Abuse story: As someone browsing the public repository, I search
  files and commit history so that I can recover a real API key.
  Expected result: only placeholders and fake test values are present.