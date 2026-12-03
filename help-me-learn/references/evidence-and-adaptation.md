# Evidence and adaptation

This skill is an educational workflow, not a clinical intervention or diagnostic tool. Its design draws on the supplied research notes and output-style example. Those documents have not been independently fact-checked in this package.

## What was retained

The community research notes emphasize individual differences, low-friction starting steps, interactive practice, external progress records, and easy re-entry. These inform configurable product behavior. They do not establish that any method works for every person with ADHD.

The longer framework inspired source triage, worked applications, and visual explanations. Its broad biological explanations, precise timing claims, and product recommendations are not adopted as verified facts. The example `i-have-adhd` skill inspired visible next actions and concise formatting, but not statements such as everything off-screen being forgotten or a global mode that persists across unrelated tasks.

## Defaults, not findings

One question per turn, 3–5 questions per chapter, a short visible roadmap, and optional time blocks are design defaults. Small single-idea units bound working-memory load and clarify the next action; short 3–5 question sets and one-at-a-time presentation reduce forward hints and competing choices, though a full list aids planning and neither guarantees complete coverage. Adjust them to the learner and task. They are not clinically validated prescriptions. Do not infer that a preference for visuals defines a fixed learning style, or that short responses imply limited ability.

## When evidence is requested

Use primary research and authoritative guidance, checking population, study design, comparison, measured outcome, and limitations. Separate evidence about general learning from evidence specifically about ADHD. Label anecdotes and hypotheses. Do not turn an association into a mechanism or promise that the skill treats ADHD. If sources cannot be checked, say so and avoid invented citations.

Keep any future evidence additions concise: claim, supporting source, scope/limitations, verification date, and what instruction it changes. No external app or paid service is required by this skill.

## Verified evidence additions (2026-12-03)

- **Subgoal-labeled faded worked examples + anti-overload guard:**
  - *Claim:* Grouping procedural steps under functional subgoal labels and fading from worked examples to partial completion reduces extraneous load; pairing heavy concurrent self-explanation with brand-new worked examples can overload novices.
  - *Supporting source:* Margulieux, Morrison, & Decker (2020), *Int. J. STEM Educ.* (subgoal labels improved overall course performance and halved withdrawal/failure rates in intro CS); Barbieri et al. (2023), *Educ. Psychol. Rev.* (55 math studies, 181 effect sizes, *g* = 0.48; concurrent self-explanation negatively moderated worked-example outcomes).
  - *Scope / limitations:* Primary studies cover intro CS and K–12/undergraduate math in bounded tasks; lingering on worked examples once patterns are grasped risks expertise-reversal effects. Verified `2026-12-03`.
  - *Instruction changed:* `SKILL.md` (`## Learning loop`, `Teach`) and `references/learning-workflow.md` (`## A unit`) now sequence subgoal-labeled worked examples without concurrent heavy reflection prompts, then fade to partial completion before independent checks.
- **Interleaved discriminative contrast (`I`):**
  - *Claim:* Mixing confusable categories after brief initial blocking improves feature discrimination compared with pure blocking.
  - *Supporting source:* Brunmair & Richter (2019), *Psychol. Bull.* (59 studies, 238 effects, overall *g* = 0.42; visual categories *g* = 0.67, math *g* = 0.34, unrelated word lists *g* = -0.39).
  - *Scope / limitations:* Benefits depend on shared surface similarity across categories; interleaving unrelated domains or skipping initial exposure hurts performance. Verified `2026-12-03`.
  - *Instruction changed:* `SKILL.md` (`## Learning loop`, `Check`) and `references/assessment-generation.md` add `I — Interleaved contrast` after initial blocking for confusable failure modes/concepts.
- **Learner-constructed causal concept maps:**
  - *Claim:* Constructing bounded concept maps with explicit directional causal-verb edges yields stronger learning gains than passively studying provided diagrams.
  - *Supporting source:* Schroeder et al. (2018), *Educ. Psychol. Rev.* (142 effect sizes, *n* = 11,814, overall *g* = 0.58; constructing *g* = 0.72 vs. studying *g* = 0.43); Sundar (2022), *American Educator* (bounding focus question, directional verb propositions, spatial layout).
  - *Scope / limitations:* Derived mostly from classroom/lab concept-mapping studies; visual node sprawl degrades clarity without a bounding question. Verified `2026-12-03`.
  - *Instruction changed:* `references/resources-and-visuals.md` and `references/excalidraw.md` prioritize learner-constructed/completed maps and enforce focus questions, causal-verb arrows, failure edges, spatial contiguity, and zero dangling nodes.
- **Pre-attempt confidence calibration / foresight bias:**
  - *Claim:* Visible solutions during study inflate judgments of future recall (foresight bias); closed-book retrieval with pre-attempt confidence checks surfaces miscalibration.
  - *Supporting source:* Koriat & Bjork (2005), *J. Exp. Psychol. Learn. Mem. Cogn.* (experimental foresight-bias demonstrations).
  - *Scope / limitations:* Lab verbal/cue-target tasks rather than longitudinal software-engineering courses; optional confidence prompts must stay lightweight to avoid friction. Verified `2026-12-03`.
  - *Instruction changed:* `references/assessment.md`, `assets/answer-review.md`, `references/state-schema.md`, and `scripts/session_state.py` support optional pre-attempt `confidence` (`1..5`) and calibration mismatch review.
- **Pragmatic operational heuristics (not RCT cutoffs):**
  - *Claim / scope:* The `<= 25` concept-map node cap, `<= 30%` session due-review budget cap, expanding spaced-retrieval intervals scaled to retention goal, and Bloom *Apply*-level prerequisite flagging before *Analyze*/*Create* goals are **pragmatic engineering heuristics** operationalizing cognitive-load, spacing (Cepeda et al., 2006, 839 verbal-recall assessments), and ACM/IEEE CS2023 curriculum guidance—**not** empirically derived clinical or RCT cutoffs. Verified `2026-12-03`.
  - *Instruction changed:* `references/learning-workflow.md`, `references/resources-and-visuals.md`, `references/state-schema.md`, and `scripts/session_state.py` (`due`) apply these limits as adjustable defaults.
