# Image hardening

## Before and after comparison

| Measure | Naive image | Hardened image |
|---|---|---|
| Image size | 1.93 GB (507 MB content size) | Pending |
| User running the API | root (UID 0) | Pending |
| Files copied that should not be there | .git, .github, .venv, .coverage, caches, tests and docs | Pending |
| Secret visible with docker inspect or history | Yes | Pending |
| HIGH + CRITICAL vulnerabilities (Trivy) | Pending | Pending |
| Of which with a fix available | Pending | Pending |
| Hadolint warnings | 3 | Pending |
| Trivy config findings (HIGH, CRITICAL) | 2 (1 HIGH and 1 CRITICAL) | Pending |

## Step 1 - Naive Docker image

The image was built successfully and both the health
endpoint and the tasks endpoint worked as expected.

Docker also displayed two warnings:
- SecretsUsedInArgOrEnv
- JSONArgsRecommended

### Question 1 - Unnecessary files

The COPY instruction copies the whole project into the
image, including .git, .venv, .github, test files and
Python caches.

The .git folder is a problem because it contains the
commit history, which could contain old secrets.

The .venv folder is not needed because the dependencies
are already installed during the Docker build. It also
makes the image bigger.

The .env file was not present, but .env.example was copied.
If a real .env file had been present, it could have exposed
credentials inside the image.

### Question 2 - API key exposure

The API key is visible when running docker inspect
and docker history, even when the container is stopped.

We checked this with:

```bash
docker inspect taskboard:naive --format '{{json .Config.Env}}'
docker history --no-trunc taskboard:naive
```

This means that someone who has access to the image
can retrieve the key.

It is similar to what we saw with Git in Session 4.
Removing a secret from the current file does not
necessarily remove it from the previous versions.

### Question 3 - Running as root

The id command shows that the application runs as
root with UID 0.

If someone exploits a vulnerability in the application,
they could have more permissions inside the container
and modify files that a normal user cannot access.

Running the application as a non-root user would
reduce the impact of an attack.

## Step 2 - Dockerfile linting

We used Hadolint and Trivy 0.77.0 to check
the first version of our Dockerfile.

Hadolint reported 3 warnings.

Trivy performed 27 checks. 24 passed and 3 failed:
- 1 LOW
- 1 HIGH
- 1 CRITICAL

We ran both scans twice and got the same results.

## Findings

### Hadolint

| ID | Explanation | Planned fix |
|---|---|---|
| DL3042 | Pip keeps downloaded packages in its cache even though we do not need them in the final image. | Use pip install with --no-cache-dir. |
| DL3064 | The API key is directly written in the Dockerfile and can be retrieved from the image. | Remove the ENV instruction containing the key and provide the key when starting the container. |
| DL3025 | CMD uses the shell form, which can cause problems when Docker sends signals to stop the application. | Use the JSON form of CMD. |

### Trivy config

| ID | Severity | Explanation | Planned fix |
|---|---|---|---|
| DS-0002 | HIGH | The application runs as root, which gives it more permissions than it needs. | Create a dedicated non-root user and use the USER instruction. |
| DS-0026 | LOW | Docker does not have a health check to see if the application is still responding correctly. | Add a HEALTHCHECK using the /health endpoint. |
| DS-0031 | CRITICAL | The API key is stored in the image through an ENV instruction. Anyone with access to the image can inspect it. | Remove the key from the Dockerfile and pass it at runtime. |

### Secret detection

In our case, both Hadolint and Trivy detected the
API key in the Dockerfile.

Hadolint reported DL3064 and Trivy reported DS-0031.
Docker itself also displayed a warning during the build.

Even though the value used in this lab is fake,
the way it is stored is still insecure.

Different scanners can detect different problems,
and their results can also change depending on the
version used. We should not rely on a single scanner
or assume that an image is secure just because a scan passes.

### References

- https://github.com/hadolint/hadolint
- https://github.com/hadolint/hadolint/wiki/DL3025
- https://github.com/hadolint/hadolint/wiki/DL3042
- https://avd.aquasec.com/misconfig/ds-0002
- https://avd.aquasec.com/misconfig/ds-0026
- https://avd.aquasec.com/misconfig/ds-0031