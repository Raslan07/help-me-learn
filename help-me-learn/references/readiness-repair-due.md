# Readiness, repair drafts, and due queue

`readiness`, `repair`, and `due` in `scripts/session_state.py` are read-only: they never acquire write locks, mutate state, or change `revision`.

## Prerequisite readiness

```text
python "<skill>/scripts/session_state.py" readiness "<learner>/state.json" --chapter ch2
```

`readiness` traverses all transitive `prerequisite_outcome_ids` of the target chapter's outcomes. Unknown IDs, duplicates, self-dependencies, and cycles fail validation with the cycle path.

- Every transitive prerequisite must be `demonstrated-independently` for `readiness: "ready"`. Any `unassessed`, `needs-practice`, or `demonstrated-with-help` prerequisite yields `not_ready` with `details.gaps` ordered dependencies-first.
- Readiness reports recorded evidence rather than gating progress: offer focused repair while letting the learner proceed if they choose. A chapter without declared prerequisites reports `ready` even when its own outcomes are `unassessed`.
- **`bloom_warnings`:** When an outcome has `bloom_level` in `("analyze", "evaluate", "create")` and any direct or transitive prerequisite lacks `bloom_level` or has `bloom_level == "understand"`, `details.bloom_warnings` flags the gap so foundational application can be checked before higher-order synthesis.

## Repair drafts

```text
python "<skill>/scripts/session_state.py" repair "<learner>/state.json" --chapter ch2 --generate
```

Lists `needs-practice` outcomes in the chapter and its transitive prerequisites. Adding `--generate` drafts one generic explanation/example prompt per gap (`kind: "repair"`, `requires_agent_review: true`) under each outcome's **owning chapter**.

Drafts are unsaved and reserve nothing. Select one manageable gap, verify or adapt the prompt, prepare acceptance criteria before collecting an answer, save the question and `kind: "repair"` attempt with actual assistance via `update`, and link the new evidence to the original outcome.

## Spaced-retrieval due queue and scheduling

```text
python "<skill>/scripts/session_state.py" due "<learner>/state.json" [--date YYYY-MM-DD]
python "<skill>/scripts/session_state.py" schedule "<learner>/state.json" [--date YYYY-MM-DD] [--dry-run]
python "<skill>/scripts/session_state.py" update "<learner>/state.json" --from "<learner>/candidate.json" --auto-schedule [--date YYYY-MM-DD]
```

`due` resolves `"today"` from `preferences.timezone` when configured (falling back to UTC) or uses explicit `--date`. Every outcome with recorded evidence is partitioned into exactly one bucket:

- **`due_outcomes`:** Latest attempt specifies `next_review_date <= target_date`, sorted earliest first (includes `days_since_due` and `bloom_level` when set).
- **`scheduled_outcomes`:** Latest attempt specifies `next_review_date > target_date` (includes `days_until_due`).
- **`unscheduled_outcomes`:** Outcome has evidence, but its latest attempt omits `next_review_date` (prevents silent queue drops).

Use `schedule` or `update --auto-schedule` so the helper computes `next_review_date` deterministically from attempt history instead of manual LLM date arithmetic:

| Latest outcome result | Next review interval |
| --- | --- |
| Consecutive independent passes (`assistance: "none"`, uncontaminated) | `1, 4, 14, 45` days |
| Pass with help (`hint`, `solution`, or `worked`/`faded` `fading_step`) | `1` day |
| Fail (`needs-practice`, including failed `delayed-retrieval`) | Reset to `1` day |

Follow `recommended_session_cap_note` by capping spaced-retrieval review items at `<= 30%` of the current session budget so review supports rather than crowds out new study. Refer to due items as **"ready for a refresher"**; never use `"overdue"` or shame language.
