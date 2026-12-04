# Assessment and feedback

## Prepare the set

For question types, coverage, and sequencing, read [generating question sets](assessment-generation.md). Use the guidance below to collect and review attempts.

Map each question to one or more taught outcomes (`<= 3` outcomes per chapter). Prepare expected reasoning, acceptable alternatives, and likely misconceptions before collection (`show` redacts criteria by default; pass `--include-keys` to reveal). When persisting `chapter-check` questions in JSON state, record structured `criteria` (`core_insight`, `accepted`, `partial_boundary`, `misconceptions`) and `criteria_sha` (see [state fields](state-fields.md) for the schema). Typically use 3–5 questions, adjusted to the learner's time and outcome coverage; if time permits fewer, explicitly leave uncovered outcomes `unassessed`.

Use explanation, application, and transfer appropriately. Multiple choice can reduce response effort, but a correct selection alone is weak evidence of reasoning; ask for a brief reason when needed. For design, writing, or other open-ended work, define relevant criteria rather than a single prescribed answer.

Keep the answer key separate from learner-facing prompts. In file workflows, use a separate agent-notes file if needed; this is presentation separation, not secret storage. Never describe local files as inaccessible to the learner.

## Collect

Follow [SKILL.md](../SKILL.md#hard-rules) for one-question-per-turn presentation, neutral between-question acknowledgments, and post-set evaluation (switch to immediate feedback if requested, and do not withhold help to protect a score).

Gate pre-attempt confidence prompts on `preferences.confidence_prompts` (default `"off"`). Only when enabled or explicitly requested for closed-book `chapter-check` or `delayed-retrieval` items, ask for a brief confidence rating (`1–5` or `low/medium/high`) before revealing feedback, storing `1–5` in `attempt.confidence`.

Store each attempt rather than overwriting earlier responses, recording `criteria_sha` when available plus `assistance` (`none`, `hint`, `solution`) and optional `fading_step` (`worked`, `faded`, `independent`). A copied revealed solution is not independent evidence; use a fresh equivalent problem to check subsequent understanding.

## Evaluate

Compare reasoning with the outcome and criteria, not exact wording. Identify the earliest consequential error and its effect. Credit correct intermediate steps. Ask a narrow follow-up if the answer is too ambiguous to evaluate. Accept valid alternatives, including those missing from the original key; correct a flawed key or question openly.

In every chapter review, include an explicit outcome coverage summary line:

`Assessed: X/Y outcomes; application evidence for Z/Y.`

Keep feedback proportional to the answer. For each answer provide:

1. What worked (credit valid alternative methods cleanly without invented criticism).
2. The actual gap, linked to the learner's words or step (include only when a gap exists; omit when fully correct).
3. A correct worked solution or confirmation with necessary reasoning.
4. Why their method fails here, or what conditions make a valid alternative work.
5. A fresh retry with the answer withheld initially (required when a meaningful gap or overconfident error occurred; omit or offer as an optional extension when solid).

Use the [review template](../assets/answer-review.md) if creating a review artifact, removing unused optional fields. When a supplied pre-attempt confidence rating diverges from performance (high confidence on an error — foresight bias — or low confidence on a solid independent answer), note the calibration mismatch explicitly. Cite relevant page/section locators when available. Never invent the learner's reasoning.

## Evidence labels

The 4 valid outcome statuses and the full `assistance` × `fading_step` × fresh-question eligibility matrix are defined in [state fields](state-fields.md) (single source of truth):

- **`unassessed`**: No interpretable attempt for this outcome; presentation or skipping does not change this.
- **`needs-practice`**: An attempt shows a substantive gap.
- **`demonstrated-with-help`**: Correct reasoning/application with `assistance` (`hint`/`solution`), `fading_step` (`worked`/`faded`), or retry on a question with an earlier assisted attempt.
- **`demonstrated-independently`**: Correct reasoning/application with `assistance: none`, `fading_step: independent` (or `null`), on a fresh question with **no earlier assisted attempt**.

Apply labels per outcome, not by averaging chapter scores. One wrong answer does not erase unrelated evidence.

Store later retention checks as dated attempts with `kind: delayed-retrieval`. Attempt history is append-only and never rewritten:
- **Failed `delayed-retrieval`:** sets the outcome status to `needs-practice` (evidence pointer updated to that attempt) and resets the review interval to `1` day.
- **Passed `delayed-retrieval` (`demonstrated-independently`):** preserves the outcome status and advances the review ladder (`[1, 4, 14, 45]` days via [readiness, repair, and due](readiness-repair-due.md)).
- **Passed `delayed-retrieval` (`demonstrated-with-help`):** schedules a `1`-day review interval.

## Example of fair review

Question: Add 1/2 and 1/3 and explain your method.

Learner: “2/5, because I add the tops and bottoms.”

Feedback: “You identified the numerators and denominators. The gap is adding denominators: halves and thirds are different-sized pieces. Rewrite them as sixths: 1/2 = 3/6 and 1/3 = 2/6, so the sum is 5/6. Adding tops and bottoms does not preserve the quantities in this addition. Try 1/2 + 1/4 using equal-sized pieces.”

A learner who correctly uses decimals or another valid method gets credit. If that method does not show an explicitly assessed outcome, such as constructing a common denominator, ask for that step rather than marking the whole answer wrong.


## Question set structure

Use explanation, application, transfer/misconception, optional worked-reverse, and interleaved contrast questions as described in [assessment generation](assessment-generation.md). Map each to the specific outcomes it assesses. Question count alone does not establish outcome coverage or mastery.
