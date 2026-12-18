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
| Hadolint warnings | Pending | Pending |
| Trivy config findings (HIGH, CRITICAL) | Pending | Pending |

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

### Question 2 - API key exposure

The API key is visible when running docker inspect
and docker history, even when the container is stopped.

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