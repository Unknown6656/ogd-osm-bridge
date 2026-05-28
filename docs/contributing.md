# Contributing

Short guide for humans and AI agents working on this repository.

## Branching

- `main` is protected. No direct commits; everything lands via merge request / pull request after review.
- Feature branches are named one of:
  - `wp-<id>-<short-slug>` — work-package-aligned work, e.g. `wp-d-http-service`, `wp-a-parser-model`.
  - `feat/<scope>-<short-slug>` — cross-cutting work that does not map to a single WP, e.g. `feat/core-cache-eviction`.
  - `fix/<scope>-<short-slug>` for bug fixes.
- Keep branches short-lived. Rebase onto `main` before opening the merge request.

## Commit Style

[Conventional Commits](https://www.conventionalcommits.org/). The accepted prefixes:

- `feat:` — new user-visible capability
- `fix:` — bug fix
- `docs:` — documentation only
- `chore:` — tooling, deps, repo housekeeping
- `refactor:` — code change with no behavioural change
- `test:` — adding or correcting tests

One change per commit where practical. The first line stays under ~72 chars; wrap the body at ~100. Reference WP ids in the body when relevant (`Refs: WP-D`).

## Review Etiquette

- At least one approving review before merge.
- CI must be green. Do not merge with failing checks; fix the root cause or document the exception in the PR description.
- Link to the relevant work-package plan in the PR description (e.g. `plans/WP-D-http-service.md`). The reviewer should be able to map the change to its brief.
- Prefer small, reviewable PRs over end-of-WP mega-merges.

## Claiming a Work Package

1. Open the relevant `plans/WP-<id>-*.md` file.
2. In the frontmatter, set:
   - `status: in_progress`
   - `owner: <your-handle>`
   - `started: <ISO 8601 UTC, e.g. 2026-05-28T15:30:00Z>`
3. Append a Progress Log entry with the same timestamp.
4. Tick task checkboxes as you go (`- [x]`). Use `- [~]` for scaffold-only items that need follow-up.
5. When acceptance criteria pass, set `status: review`. After approving review → `status: done`, fill `completed`.
6. **Do not edit another WP's frontmatter**, except to update `blocks` reverse links if you legitimately unblocked something.

## Documenting Decisions

If your change introduces or settles a significant choice (storage backend, framework swap, public-API breaking shape), add an ADR. Use [`docs/adr/0000-template.md`](./adr/0000-template.md) and link the ADR from the code or doc page that depends on it.
