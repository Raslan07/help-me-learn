# Assessment: Generating question sets

## When to use this reference

Read when creating chapter questions or assessing a custom topic. [Assessment](assessment.md) covers collection, grading, and evidence. These adjustable patterns do not prescribe test length or prove mastery.

## Base pattern: 1–3+ questions per outcome (chapter `<= 3` outcomes)

Aim for one or two angles per taught outcome so a chapter set stays compact (typically 3–5 questions across `<= 3` chapter outcomes, or up to 6 when covering two angles for all three). A question may target two related outcomes if its criteria distinguish their evidence.

| Type | What it checks | Example |
| --- | --- | --- |
| **E — Explanation** | Restate an idea in the learner's own words. | “What does the numerator tell you?” |
| **A — Application** | Use the concept in a fresh concrete case. | “Represent 3/5 with a rectangle. Explain your choices.” |
| **T — Transfer or misconception** | Handle a boundary, changed condition, or plausible mistake. | “Is 5/3 greater than 1? Explain your reasoning.” |
| **W — Worked reverse** | Explain or reconstruct the reasoning behind a supplied solution. | “Why does 1/2 + 1/4 equal 3/4? Explain the first step.” |
| **I — Interleaved contrast** | Discriminate among confusable categories or failure modes mixed across recent units. | “Given 1/2 + 1/3 and 1/2 × 1/3 mixed together, classify which requires a common denominator and why.” |

Worked reverse reveals the answer to assess justification, not independent solution production; record the help supplied. During teaching, present a subgoal-labeled worked example without concurrent heavy reflection prompts so brand-new examples do not overload the learner; pair **W** with a faded (partial-completion) follow-up or use it after initial example study before independent production.

Use **I — Interleaved contrast** only after brief initial familiarity (blocking) on each category: mix 2–3 confusable categories or failure modes in unpredictable order so the learner practices feature discrimination rather than one-rule repetition. Keep interleaved items within confusable concepts from the current or recent units; avoid interleaving unrelated domains.

## Map outcomes to questions

| Questions per outcome | Pattern | Appropriate scope |
| --- | --- | --- |
| 1 | E or A | Quick diagnostic; leave other angles unassessed. |
| 2 | E + A | Definition and use. |
| 2–3 | E + A + T | Deeper coverage including a misconception. |
| 3+ | Add W or I where useful | Extended reasoning or post-blocking contrast across confusable categories; retention still needs a later check. |

A five-question set might use Q1 E and Q2 A for outcome 1, Q3 E/A and Q4 T for outcome 2, and Q5 E for outcome 3, reporting `"Assessed: 3/3 outcomes; application evidence for 2/3."` (or adding Q6 A so outcome 3 also gets application evidence). State explicitly what remains unassessed whenever time or scope caps the set.

## Sequence without giving away answers

Start with an accessible explanation or application, then deepen the challenge. Place misconceptions and interleaved contrast (**I**) after baseline familiarity on individual categories. Check for answer leakage: one question's definition or solution may answer another. One-at-a-time presentation reduces forward hints but cannot prevent earlier questions priming later answers.

Avoid: “The numerator, which counts selected pieces, tells you what?” Prefer: “What does the numerator tell you?” Use “Explain your reasoning” or “Show the steps” when the outcome requires more than a final answer.

## Prepare acceptance criteria first

Prepare acceptance criteria before collecting answers (`show` redacts criteria by default; pass `--include-keys` to reveal). For each question, record its `outcome_ids` and structured `criteria` (`core_insight`, `accepted`, `partial_boundary`, `misconceptions`) plus `criteria_sha` when persisting `chapter-check` questions in JSON state (see [state fields](state-fields.md)). Keep this key separate from learner-facing prompts; local notes remain presentation separation, not secret storage.

For fractions, watch for swapped numerator/denominator meanings, unequal pieces, or assuming every fraction is below one. A numerator **can** be zero; a denominator cannot. Accept valid visual, verbal, numeric, or alternative procedural answers when they demonstrate the intended outcome.

Link inspected source IDs and locators using the [extraction schema](extraction-schema.md). Check the key against the source before evaluating; correct a flawed question or key openly.

## Custom topics and domain patterns

For an unprepared topic, list taught outcomes, select E or A questions, and build a short set. Clarify ambiguous answers with a follow-up. Do not introduce new material to fill a question quota.

| Domain | E | A | T | W | I |
| --- | --- | --- | --- | --- | --- |
| Math or coding | Describe the mechanism | Solve a fresh problem | Change a constraint | Justify a worked step | Classify and solve mixed confusable cases |
| History, philosophy, design | State the claim | Apply it to a case | Examine a counterargument | Reconstruct the argument | Contrast mixed eras, schools, or causes |
| Writing or composition | Identify a technique | Try it in a short piece | Explain when it fails | Analyze how an example works | Distinguish confusable devices in mixed excerpts |
