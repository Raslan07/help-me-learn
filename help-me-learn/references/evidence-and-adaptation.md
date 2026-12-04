# Evidence and adaptation

This skill is an educational workflow, not a clinical intervention or diagnostic tool. Its operational defaults draw on community ADHD study notes (`help-me-learn-adhd-research-notes.md`) and an example output-style skill (`i-have-adhd`), which serve as practical design inspirations rather than clinically validated prescriptions. The specific learning-science studies in the verified section below were cross-checked against their published DOIs/URLs and meta-analytic or abstract summaries on `2026-12-03`.

## Provenance and what was retained

Community notes (`help-me-learn-adhd-research-notes.md`) emphasize individual differences, low-friction starting steps, interactive practice, external progress records, and easy re-entry. These inform configurable product behavior; they do not establish that any method works for every person with ADHD.

The longer framework inspired source triage, worked applications, and visual explanations; its broad biological explanations, precise timing claims, and product recommendations are excluded as unverified. The external `i-have-adhd` example skill inspired visible next actions and concise formatting (attribution: external inspiration only, not bundled in this repository; its own external license is separate from this MIT-licensed repository), excluding claims such as everything off-screen being forgotten or a global mode that persists across unrelated tasks.

## Defaults, not findings

One question per turn, `<= 3` outcomes per chapter (typically 3–5 questions), a short visible roadmap, and optional time blocks are design defaults. Small single-idea units bound working-memory load and clarify the next action; one-at-a-time presentation reduces forward hints and competing choices, though a full list aids planning and neither guarantees complete coverage. Adjust defaults to the learner and task; they are not clinically validated prescriptions. Never infer that a preference for visuals defines a fixed learning style, or that short responses imply limited ability.

## When evidence is requested

Use primary research and authoritative guidance, checking population, study design, comparison, measured outcome, and limitations. Separate general learning evidence from ADHD-specific evidence. Label anecdotes and hypotheses, and avoid turning an association into a mechanism or claiming the skill treats ADHD. If sources cannot be checked, say so and cite no unverified claims.

Keep future evidence additions concise: claim, supporting source with DOI or URL, scope/limitations, verification method and date, and what instruction it changes. No external app or paid service is required by this skill.

## Verified evidence additions (2026-12-03)

*Verification method:* Each entry below was verified on `2026-12-03` by cross-checking its author, venue, and reported effect sizes against the cited DOI/URL and published meta-analytic or abstract summaries (labeled as reported in summary where full primary-study reanalysis was not performed).

- **Subgoal-labeled faded worked examples + anti-overload guard:**
  - *Claim:* Grouping procedural steps under functional subgoal labels and fading from worked examples to partial completion reduces extraneous load; pairing heavy concurrent self-explanation with brand-new worked examples can overload novices.
  - *Supporting sources:* Margulieux, Morrison, & Decker (2020), *Int. J. STEM Educ.*, [PDF](https://www.raspberrypi.org/app/uploads/2020/07/Using-subgoal-labels-to-reduce-cognitive-load-in-introductory-programming.pdf) (as reported in abstract/summary: subgoal labels improved overall course performance and halved withdrawal/failure rates in introductory programming); Barbieri et al. (2023), *Educ. Psychol. Rev.*, [DOI: 10.1007/s10648-023-09745-1](https://doi.org/10.1007/s10648-023-09745-1) (as reported in meta-analytic summary: 55 math studies, 181 effect sizes, *g* = 0.48, *p* = 0.01; concurrent self-explanation negatively moderated worked-example outcomes).
  - *Scope / limitations:* Primary studies cover introductory CS and K–12/undergraduate math in bounded tasks; lingering on worked examples once patterns are grasped risks expertise-reversal effects. Verified `2026-12-03`.
  - *Instruction changed:* [SKILL.md](../SKILL.md) (`## Learning loop`, `Teach`) and [learning-workflow.md](learning-workflow.md) (`## A unit`) sequence subgoal-labeled worked examples without concurrent heavy reflection prompts, then fade to partial completion before independent checks.
- **Interleaved discriminative contrast (`I`):**
  - *Claim:* Mixing confusable categories after brief initial blocking improves feature discrimination compared with pure blocking.
  - *Supporting source:* Brunmair & Richter (2019), *Psychol. Bull.*, [DOI: 10.1037/bul0000209](https://doi.org/10.1037/bul0000209) (as reported in meta-analytic/abstract summary: 59 studies, 238 effects, overall *g* = 0.42; visual categories *g* = 0.67, math *g* = 0.34, unrelated word lists *g* = -0.39).
  - *Scope / limitations:* Benefits depend on shared surface similarity across categories; interleaving unrelated domains or skipping initial exposure hurts performance. Verified `2026-12-03`.
  - *Instruction changed:* [SKILL.md](../SKILL.md) (`## Learning loop`, `Check`) and [assessment-generation.md](assessment-generation.md) add `I — Interleaved contrast` after initial blocking for confusable failure modes/concepts.
- **Learner-constructed causal concept maps:**
  - *Claim:* Constructing bounded concept maps with explicit directional causal-verb edges yields stronger learning gains than passively studying provided diagrams.
  - *Supporting sources:* Schroeder et al. (2018), *Educ. Psychol. Rev.*, [DOI: 10.1007/s10648-017-9403-9](https://doi.org/10.1007/s10648-017-9403-9) (as reported in meta-analytic/abstract summary: 142 effect sizes, *n* = 11,814, overall *g* = 0.58; constructing *g* = 0.72 vs. studying *g* = 0.43); Sundar (2022), *American Educator*, [article](https://www.aft.org/ae/spring2022/sundar) (bounding focus question, directional verb propositions, spatial layout).
  - *Scope / limitations:* Derived mostly from classroom/lab concept-mapping studies; visual node sprawl degrades clarity without a bounding question. Verified `2026-12-03`.
  - *Instruction changed:* [resources-and-visuals.md](resources-and-visuals.md#concept-and-process-maps) holds the canonical 5-point concept-map check (linked by [excalidraw.md](excalidraw.md)) prioritizing learner-constructed/completed maps.
- **Pre-attempt confidence calibration / foresight bias:**
  - *Claim:* Visible solutions during study inflate judgments of future recall (foresight bias); closed-book retrieval with optional pre-attempt confidence checks surfaces miscalibration.
  - *Supporting source:* Koriat & Bjork (2005), *J. Exp. Psychol. Learn. Mem. Cogn.*, [PubMed](https://pubmed.ncbi.nlm.nih.gov/17128596/) (experimental foresight-bias demonstrations).
  - *Scope / limitations:* Lab verbal/cue-target tasks rather than longitudinal software-engineering courses; pre-attempt prompts add friction and stay gated behind `preferences.confidence_prompts` (default `"off"`). Verified `2026-12-03`.
  - *Instruction changed:* [assessment.md](assessment.md), [answer-review.md](../assets/answer-review.md), and [state-fields.md](state-fields.md) support gated pre-attempt `confidence` (`1..5`) and calibration mismatch review.
- **Pragmatic operational heuristics (not RCT cutoffs):**
  - *Claim / scope:* The `<= 25` concept-map node cap (and `<= 9` per-scene suggestion), `<= 30%` session due-review budget cap, `[1, 4, 14, 45]`-day spaced-retrieval ladder, and `readiness` `bloom_warnings` (flagging `analyze`/`evaluate`/`create` outcomes whose prerequisite sits below `apply`) are **pragmatic engineering heuristics** operationalizing cognitive-load, spacing (Cepeda et al., 2006, *Psychol. Bull.*, [PubMed](https://pubmed.ncbi.nlm.nih.gov/16719566/), as reported in abstract summary: 839 assessments across 317 experiments on verbal recall), and ACM/IEEE/AAAI CS2023 curriculum guidance ([Knowledge Areas](https://csed.acm.org/knowledge-areas/))—**not** empirically derived clinical or RCT cutoffs. Verified `2026-12-03`.
  - *Instruction changed:* [learning-workflow.md](learning-workflow.md), [resources-and-visuals.md](resources-and-visuals.md), and [readiness-repair-due.md](readiness-repair-due.md) apply these defaults and surface `bloom_warnings` via the `readiness` helper.
