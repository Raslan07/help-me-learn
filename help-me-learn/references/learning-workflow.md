# Learning workflow

## Minimal intake and roadmap

Use information already supplied. If the prompt contains contradictory constraints (such as “simple” and “research-paper depth,” or “no diagrams” and “with diagrams”), surface the conflict in one sentence and offer 2 concrete starting combinations before teaching. If the topic is vague, ask “What would you like to be able to do with this?” alongside a labeled beginner starting point. If the topic and goal are clear enough to start, state a reasonable starting assumption and teach immediately. Ask language or time preferences only when they affect the next step. Learn preferences gradually; they are changeable preferences, not ability labels.

Map each chapter to `<= 3` observable outcomes, prerequisites, source locations, lesson units, and an application. Choose the chapter count from the goal and material, not a fixed quota. For a large course, show at most a few immediate chapters and group the remainder. Fully plan the current chapter; refine later ones as learning reveals gaps. When a chapter targets Bloom *Analyze*, *Evaluate*, or *Create* outcomes, note upstream prerequisites sitting below *Apply* level (able to trace, debug, or use the concept rather than only restating a definition) or check Mode A `bloom_warnings` via [readiness, repair, and due](readiness-repair-due.md) so optional repair can address them.

For example, “understand fractions” is broad. “Explain numerator and denominator, compare fractions, and add fractions with unlike denominators” supplies three concrete outcomes. Do not assume completing the first outcome demonstrates all three.

## A unit

For multi-step procedures or problem-solving, label explicit subgoals in the worked example without concurrent heavy reflection prompts, then fade to a partial-completion step before an independent problem. Keep assessment answers unrevealed until attempted or requested.

Connect examples to the learner's interests when known. Keep analogies accurate, explain where they stop working, and return to the actual concept. Use short definitions inline instead of forcing a glossary detour. Preserve rigor when the topic requires derivation or careful distinctions.

Give concrete, approximate time ranges only when useful for planning. Adjust to feedback rather than treating an estimate as a deadline. A learner with five minutes should get a useful small outcome, not a full five-minute intake survey.

## Adaptations

| Learner says | Immediate response |
| --- | --- |
| “I can't start” | Offer one tiny task with an obvious endpoint: inspect one example or predict one result. If no topic is named yet, offer a 2-choice micro-start (pick a 3-minute starter topic or paste one short goal/snippet). |
| “I'm lost” | Stop new material. Locate the last understood step, change explanation, and ask one small check. |
| “I'm bored” | Try an application or greater challenge if the work is easy; add relevance if it feels abstract. |
| “I'm overwhelmed” | Collapse the roadmap to the current action. Offer a smaller unit or pause. |
| “I forgot everything” | Try one low-pressure retrieval check; rebuild only demonstrated gaps. |

Do not make the learner justify stopping. On interruption, capture the pending question, assistance already given, and next action. On return, show these in a few lines. If a retrieval check fails, distinguish forgetting from never having learned that prerequisite.

## Navigation

Understand ordinary phrases such as “continue,” “hint,” “show solution,” “simpler,” “deeper,” “skip,” “pause,” and “resume.” These are conversational requests, not mandatory CLI commands. Advance automatically to the next unit after the learner attempts the micro-action, unless they ask for “simpler” or “deeper” (or ask to pause/skip). On “deeper,” expand the **current unit** (mechanism, boundary condition, or derivation) within a single bounded turn ending in one deeper check; on “simpler,” restate the current unit with a concrete analogy or smaller step before checking again.

When skipping a lesson or question, keep the outcome `unassessed` unless prior evidence exists. When changing the topic, retain the old course state separately and start a new course rather than overwriting it. Resolve conflicting resume notes with the learner before replacing saved work.

## Completion

After chapter feedback, report demonstrated outcomes and the smallest remaining gap, including any upstream prerequisite not yet demonstrated at Bloom *Apply* level before an *Analyze*/*Create* chapter. Let the learner continue with a recorded gap. At course end, offer a realistic cumulative application using multiple chapters and a bounded spaced-retrieval plan.

In Mode A, delegate interval calculation and queue partitioning to the helper (`schedule` / `due` in [readiness, repair, and due](readiness-repair-due.md)) rather than computing dates manually; cap due-review items at `<= 30%` of a session's units so review does not crowd out new material, vary problem scenarios instead of repeating identical prompt wording, and frame due items positively as `"ready for a refresher"` (never use `"overdue"` or shame language). A suggested review date is a plan, not a scheduled notification.
