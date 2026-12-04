# State helper commands

Use `scripts/session_state.py` (Python 3.10+ standard library only) for validated, atomic progress updates. Quote paths containing spaces; the destination parent directory must already exist. For where to store state, see [persistence choices](persistence.md); for schema fields and invariants, see [state fields](state-fields.md).

## Commands

```text
python "<skill>/scripts/session_state.py" init "<learner>/state.json" --topic "Fractions" --goal "Add unlike fractions"
python "<skill>/scripts/session_state.py" show "<learner>/state.json" [--include-keys]
python "<skill>/scripts/session_state.py" validate "<learner>/state.json"
python "<skill>/scripts/session_state.py" update "<learner>/state.json" --from "<learner>/candidate.json" [--auto-schedule [--date YYYY-MM-DD]] [--break-lock [--lock-max-age 300]]
python "<skill>/scripts/session_state.py" unlock "<learner>/state.json" [--break-lock] [--lock-max-age 300]
python "<skill>/scripts/session_state.py" migrate "<learner>/state.json"
```

For `readiness`, `repair`, `due`, and `schedule`, see [readiness, repair, and due](readiness-repair-due.md).

- **`init`:** Creates a valid initial state with a generated `course_id` (UUID4) and `min_helper_version`. Refuses any target inside the skill folder, and warns if the target is inside a git working tree and not gitignored.
- **`show`:** Prints the current state JSON, redacting `criteria`, `answer`, and `key` fields on `questions` as `"[REDACTED]"` by default. Pass `--include-keys` only when you need to inspect or verify keys internally without exposing them to the learner.
- **`validate`:** Checks schema structure, ID uniqueness, prerequisite graph, and state invariants without mutating the file.
- **`update`:** Validates the entire candidate replacement, checks `revision` and immutability invariants, increments `revision`, and atomically replaces the state file. Pass `--auto-schedule` (with optional `--date`) to compute `next_review_date` deterministically from attempt history. Scans `attempts[].answer` for common secret or token patterns and emits a non-blocking `warnings` array in stdout JSON if detected.
- **`unlock`:** Removes a stale `.lock` file left by a crashed writer; refuses unless lock age exceeds `--lock-max-age` (default `300` seconds) and the recorded same-host PID is dead.
- **`migrate`:** Idempotently upgrades existing v1 state files with `course_id` and `min_helper_version`. Compatibility policy: additive optional fields bump minor `min_helper_version`; breaking changes increment `schema_version` and require explicit migration.

## Safe candidate updates

1. Read the current state and copy it to a separate candidate file (`--from`).
2. Edit the candidate copy while preserving its current `revision` and all prior `attempts` and assessed `questions`.
3. Run `update`. Omitted fields are not merged; always keep the destination untouched until `update` atomically replaces it.

## Locking, recovery, and synced folders

- `session_state.py` writes via a sibling temporary file and atomic replacement, coordinated by an exclusive sibling `.lock` file containing JSON metadata (`pid`, `host`, `timestamp`).
- Rejected updates or failed replacements preserve the existing state file; stale revisions are rejected. Preserve malformed files for inspection rather than overwriting them with a blank session.
- If a crashed process leaves a stale `.lock`, run `unlock "<learner>/state.json" [--break-lock] [--lock-max-age 300]` or pass `--break-lock` to `update` (refused unless lock age exceeds `--lock-max-age` and the recorded same-host PID is no longer active).
- **Synced-folder caveat:** Atomic rename inside `Dropbox`, `OneDrive`, or `iCloud` folders can create `"conflicted copy"` files. Prefer `~/.help-me-learn/<course-slug>/state.json` outside git repos and synced folders.

## No-Python fallback

When Python is unavailable, validate state structure against [the state JSON Schema](../assets/state.schema.json) (`assets/state.schema.json`) using available file tools and set `"validation": "unvalidated"` in the state file until `session_state.py validate` can run.

Only the Python helper enforces cross-record and stateful invariants: `revision` checking and increment, `attempts` append-only immutability, assessed `questions` immutability, `position.assistance` and `position.hints` carry-over/reset rules, prerequisite cycle detection, `criteria_sha` verification, and `.lock` coordination.
