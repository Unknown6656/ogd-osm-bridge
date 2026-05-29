# Multi-element scenarios

Each `*.json` file in this directory bundles a **before** and **after** state
across one or more OSM elements so a validator/generator can be exercised
end-to-end without re-stitching individual `osm/*.json` snapshots.

The simpler single-element snapshots live in `../osm/` — use those when you
only need one Overpass-shaped payload. The scenarios here go further:

- They include the stored OSMPID a client recorded earlier (`stored_osmpid`).
- They include the OSM state the bridge would see today (`current_osm`).
- They include the answer the validator is expected to return
  (`expected_validation_result`).

## Files

- **`mid-update-race.json`** — A way's top-level fetch lands before its
  children are pulled, and a child is edited between the two fetches.
  Documents the agreed behavior (re-fetch the child set OR widen the time
  window — see SPECS §4 and WP-C). The expected output flags the result as
  `changed` with `child_changed=true`.
- **`unchanged-roundtrip.json`** — Stable node, identical state, OSMPID
  matches exactly. Baseline happy path for `/validate`.
- **`tag-vs-version-conflict.json`** — Way where the watched tag was removed
  AND the version bumped in the same edit. Both `version_changed` and
  `tag_changed` MUST be `true` simultaneously, proving `changed_reason` is an
  object-of-booleans (see `contracts/CHANGELOG.md` resolution #3) not a
  single enum.
