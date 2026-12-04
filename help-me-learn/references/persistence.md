# Persistence choices

Choose progress storage once per course. Start teaching on Turn 1 without setup or storage questions; offer persistence at the first natural pause.

## Decision tree

1. **Learner preference:** Follow an explicitly stated preference.
2. **Mode A (JSON state):** When a writable learner directory exists outside code repositories, store `state.json` using [state commands](state-commands.md).
3. **Mode B (`Start.md` notes):** When only vault/note storage is available (or preferred), store progress in `Start.md` via [Obsidian integration](obsidian.md).
4. **Stateless fallback:** When neither is writable, emit a copyable [resume note](../assets/resume.md) (`resume.md`) and label progress `"not persisted"`.

## Safe JSON locations

- Default to `~/.help-me-learn/<course-slug>/state.json` or a learner-chosen folder outside code repositories.
- Never write learner data inside the skill folder.
- If a target path is inside a git working tree (and not gitignored) or a synced folder (`Dropbox`, `OneDrive`, `iCloud`), warn the learner and obtain confirmation before saving.

## Course binding and modes

Bind `state.json` and `Start.md` with the same `course_id` UUID. A `course_id` mismatch triggers conflict resolution rather than timestamp guessing.

- **Mode A (JSON authoritative):** `state.json` holds validated state; `Start.md` is a derived view storing `canonical_source: json`, `course_id`, `state_location`, `state_revision`, and `last_synced`.
- **Mode B (`Start.md` authoritative):** `Start.md` stores `canonical_source: notes`, `course_id`, `note_revision`, and `last_updated`, plus an explicit resume block (`pending question + hints`, `prerequisite gaps`, `items ready for a refresher`), with linked review notes for evidence. Helper validation, prerequisite `readiness`, `repair` drafts, and automated `due` scheduling require Mode A (JSON).

## Switching modes and conflicts

Switch modes only with learner confirmation:

1. Export and verify the current record.
2. Write and verify the new record with the shared `course_id`.
3. Archive the old record without overwriting existing archives, linking the new record to the old one.

Keep the established mode if an optional tool is temporarily unavailable. When Mode A and Mode B records disagree substantively, preserve both originals, report the `course_id` and revision mismatch, and ask the learner which record is authoritative before updating.
