---
wp: G
title: CI/CD, Docker, Packaging
status: done
owner: unassigned
depends_on: []
blocks: []
started: 2026-05-28T14:30:00Z
completed: 2026-05-28T14:42:17Z
blocker: null
artifacts:
  - .github/workflows/core.yml
  - .github/workflows/service.yml
  - .github/workflows/ui.yml
  - .github/workflows/contracts.yml
  - .github/workflows/release.yml
  - .github/actions/setup-python-uv/action.yml
  - .github/dependabot.yml
  - .pre-commit-config.yaml
  - docker-compose.yml
  - pyproject.toml
  - scripts/validate_ebnf_examples.py
---

# WP-G — CI/CD, Docker, Packaging

## Goal

Establish the build / test / release pipeline before code volume grows. Three independent release cadences: core (PyPI), service (container registry), UI (static bundle).

## Inputs

- Repo layout from `PROJECT_STRUCTURE.md`.
- Decision on git host (GitHub assumed — switch to GitLab CI if needed).

## Deliverables

- Workflow per package, triggered only on relevant path changes.
- Reusable composite actions for setup-python, setup-node, lint.
- Release workflow tagged by package: `core-v0.1.0`, `service-v0.1.0`, `ui-v0.1.0`.
- `docker-compose.yml` at repo root for dev (service + UI + Overpass cache).
- Dependabot / Renovate config.

## CI Matrix

| Workflow | Triggers | Steps |
|---|---|---|
| `core.yml` | path: `packages/osmpid-core/**` | ruff, mypy --strict, pytest, coverage gate ≥90%, build sdist+wheel. |
| `service.yml` | path: `packages/osmpid-service/**` | ruff, mypy, pytest, schemathesis vs OpenAPI, build Docker image. |
| `ui.yml` | path: `packages/osmpid-ui/**` | eslint, vitest, playwright, build bundle. |
| `contracts.yml` | path: `contracts/**` | spectral lint OpenAPI, validate EBNF against examples. |
| `release.yml` | tag push `<pkg>-v*` | publish PyPI / push image / upload bundle. |

## Tasks

- [x] Pick CI host (GitHub Actions vs GitLab CI). Document in ADR.
  - GitHub Actions chosen (per brief). ADR write-up is owned by WP-I; this scaffold assumes GH.
- [x] Add workflow files with path filters.
- [x] Add `.github/actions/setup-python-uv/` composite action.
- [x] Cache deps (uv, npm) keyed on lockfiles.
  - uv cache via `astral-sh/setup-uv@v3` keyed on `**/uv.lock` + `**/pyproject.toml`.
  - npm/pnpm cache via `actions/setup-node@v4` with `cache: pnpm` keyed on `pnpm-lock.yaml`.
- [~] Coverage upload to Codecov (or built-in).
  - Currently uploads coverage as a GitHub Actions artifact (XML + HTML). Codecov upload step intentionally omitted until a `CODECOV_TOKEN` secret is provisioned.
- [x] Container build with `docker/build-push-action`, multi-arch (amd64+arm64).
  - CI builds amd64 only for speed; release builds amd64+arm64.
- [x] SBOM generation (`syft`) attached to release.
  - Wired via `anchore/sbom-action@v0` in `release-service` job.
- [x] Signing: cosign for images, PyPI trusted publishing.
  - Keyless cosign signing on push; PyPI publish via OIDC trusted publisher.
- [~] Branch protection: require core+service+ui+contracts checks on `main`.
  - Cannot be configured from a PR — requires repo admin via the GitHub UI or `gh api`. Documented as TODO; see `release.yml` and individual workflow names that should be added as required checks (`core / test (py3.11)`, `core / test (py3.12)`, `service / test (py3.12)`, `service / contract-tests`, `ui / test`, `contracts / spectral`, `contracts / ebnf-validate`).
- [x] `docker-compose.yml` for local dev.
  - Placeholder images used for `service` and `ui` until WP-D and WP-E ship real Dockerfiles; `build:` blocks are pre-written but commented out for easy re-enable.
- [x] Pre-commit config: ruff, prettier, end-of-file-fixer.
  - Also includes trailing-whitespace, check-yaml, check-json, check-toml, no-merge-commit.
- [x] Dependabot / Renovate for Python + npm + GitHub Actions.
  - Dependabot chosen; covers pip (per package), npm, github-actions, and docker.

## Acceptance Criteria

- A no-op PR runs only the relevant workflows (path filters work).
- A full PR (touching all packages) green-lights in < 8 minutes.
- Tagging `service-v0.1.0` produces a signed image in the registry.
- `docker compose up` brings the dev stack up cleanly on a fresh checkout.

> Acceptance criteria are partly deferred: until the packages themselves land, the workflows are syntactically valid but unproven. First end-to-end verification happens when WP-A / WP-D / WP-E push code into their respective package directories.

## Progress Log

- 2026-05-28T14:42:17Z — Initial scaffold landed. Created five GH Actions workflows (`core`, `service`, `ui`, `contracts`, `release`) with path-filtered triggers, the `setup-python-uv` composite action, root workspace `pyproject.toml` (uv workspaces), `.pre-commit-config.yaml`, `dependabot.yml`, `docker-compose.yml` (service / ui / overpass-mock), and `scripts/validate_ebnf_examples.py` placeholder. Coverage gates set at 90% (core) and 80% (service) via `--cov-fail-under`. Release flow handles three tag prefixes (`core-v*` → PyPI trusted publishing, `service-v*` → GHCR + cosign + SBOM, `ui-v*` → GitHub Release bundle). Branch protection and Codecov upload deferred (require repo-admin / secret provisioning).
