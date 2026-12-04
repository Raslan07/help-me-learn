# State fields, statuses, and invariants

Schema version 1 defines the JSON state structure used by `scripts/session_state.py`. Start from [initial state JSON](../assets/session-state.json).

## Top-level fields

| Field | Meaning |
| --- | --- |
| `schema_version`, `revision` | Integer `1`; nonnegative integer revision starting at `0`. |
| `course_id`, `min_helper_version`, `validation` | Additive v1 metadata: UUID4 string binding `state.json` and `Start.md`, minimum compatible helper version (e.g. `"1.2.0"`), and `"validated"` or `"unvalidated"`. |
| `topic`, `goal`, `language` | Strings; empty until known. |
| `position` | `chapter_id`, `unit_id`, `question_id` (valid IDs or `null`), `phase` (`intake`, `learning`, `assessment`, `review`, `paused`, `complete`), `assistance` (`none`, `hint`, `solution`), `hints` (array of strings). |
| `sources` | Records with `id`, `title`, `location`, `status` (`listed`, `partial`, `read`, `unavailable`), `locators` (string array), and `limitations` (string). |
| `chapters` | Records with `id`, `title`, `source_ids`, `units` (`id`, `title`), and `outcomes`. |
| `questions` | Records with `id`, `chapter_id`, `outcome_ids`, `prompt`, plus optional `criteria` and `criteria_sha`. |
| `attempts` | Append-only records with `id`, `question_id`, `answer`, `assistance`, `feedback`, and `kind`. |
| `preferences` | Learner-stated settings such as `question_presentation` (`"one-at-a-time"`), `timezone` (IANA timezone string), and `confidence_prompts` (`"off"` default or `"on"`). Store functional preferences only, never diagnoses or health claims. |
| `next_action` | One concrete action useful after interruption. |

IDs must be globally unique for `outcomes` and unique within each other collection (`units` need only be unique within their chapter). Every `question.outcome_ids` entry must belong to `question.chapter_id`. Additional JSON fields are preserved.

## Outcomes and evidence statuses

Outcome records require `id`, `description`, `status`, and `evidence_attempt_ids`. Optional fields: `prerequisite_outcome_ids` (validated DAG edges) and `bloom_level` (`"understand"`, `"apply"`, `"analyze"`, `"evaluate"`, or `"create"`).

The four outcome statuses are exact (Single Source of Truth):

- `unassessed`
- `needs-practice`
- `demonstrated-with-help`
- `demonstrated-independently`

All assessed statuses require non-empty `evidence_attempt_ids` referencing attempts whose questions target that outcome. Report `delayed-retrieval` checks separately from these four statuses.

## Assistance, fading, and fresh questions

Allowed `assistance` values: `none`, `hint`, `solution`. Optional `fading_step` values: `worked`, `faded`, `independent`.

| Condition | Maximum outcome status |
| --- | --- |
| `assistance: "none"`, `fading_step` is `"independent"` or omitted/`null`, and the question has no earlier assisted attempt | `demonstrated-independently` |
| `assistance: "hint"` or `"solution"` | `demonstrated-with-help` |
| `fading_step: "worked"` or `"faded"` | `demonstrated-with-help` |
| Retry on a `question_id` that previously had a `solution` (or assisted) attempt | `demonstrated-with-help` at most; require a fresh question for independent evidence |

## Attempts, delayed retrieval, and criteria

Attempt `kind` values: `practice`, `chapter-check`, `retry`, `delayed-retrieval` (requires ISO `date` `YYYY-MM-DD`), and `repair`. Optional validated attempt fields: `date`, `result` (`"pass"` or `"fail"`), `confidence` (`1..5`), `fading_step`, `next_review_date` (`YYYY-MM-DD`), `supersedes_attempt_id`, and `criteria_sha` (64-char hex SHA-256).

- **Failed attempts & `delayed-retrieval` semantics:** Setting `result: "fail"` on a `delayed-retrieval` attempt (or any latest attempt recorded in `evidence_attempt_ids`) requires the outcome's `status` to be `needs-practice` with that attempt ID in `evidence_attempt_ids`, and `schedule`/`--auto-schedule` resets the review interval to `1` day. Attempts with `result: "fail"` never qualify for `demonstrated-independently`. On `delayed-retrieval`, an independent pass preserves the current status and advances the spacing ladder; a pass with help schedules `1` day. History is append-only and never rewritten.
- **Pending and corrected attempts:** Save a submitted answer immediately with empty `feedback` when review is pending, then append a reviewed record with a new `id`, the same `answer` and `assistance`, and `supersedes_attempt_id` pointing to the pending record. Point outcome evidence to the reviewed record so superseded records are never double-counted.
- **Structured `criteria` and `criteria_sha`:** Optional in general and required for `chapter-check` questions:

```json
"criteria": {
  "core_insight": "...",
  "accepted": ["..."],
  "partial_boundary": "...",
  "misconceptions": ["..."]
},
"criteria_sha": "<sha256-of-canonical-json>"
```

Record `criteria_sha` on evaluated attempts for traceable regrades. Prepare criteria before collection and keep unrevealed keys out of learner-facing output.

Questions with existing attempts are immutable; create a fresh `question_id` to revise a prompt or key, and make retry questions distinct from the original.

## Position invariants and secret ban

- When `position.question_id` is `null`, `position.assistance` must be `"none"` and `position.hints` must be empty.
- During `update`, any new non-`delayed-retrieval` attempt targeting the pending `position.question_id` must carry at least `position.assistance` (`none < hint < solution`).
- Changing `position.question_id` to a different non-null question requires resetting `position.assistance` to `"none"` and clearing `position.hints` when the prior question had pending assistance or hints.
- `position.phase: "complete"` means the planned journey ended; leave skipped outcomes `unassessed` and use a new state file for a new topic.
- **Secret-persistence ban:** Never persist pasted API keys, tokens, passwords, or private keys in `attempts[].answer` or notes; redact credentials before saving.
