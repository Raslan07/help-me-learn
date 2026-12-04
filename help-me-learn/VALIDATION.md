# Validation

Validation date: 2026-12-03. Local environment: Windows, Python 3.14.3. Optional validation dependencies: pypdf 6.17.0 and PyYAML 6.0.3, installed in the parent workspace's `.validation-deps`, outside the distributable skill folder.

## Automated checks

Original baseline: 16 tests passed with PDF support enabled. The helper test suite now contains **59 tests** (all 59 passed on `2026-12-03`), including that baseline; results and scope are recorded below.

The unittest suite covers UTF-8 state and CLI output, valid updates and revisions, stale updates, duplicate JSON keys and non-finite numbers, invalid evidence links, the 3-way independent-evidence matrix (`assistance` × `fading_step` × fresh-question check), preserved attempt/question history, pending hints across resume, `show` criteria/answer/key redaction and `--include-keys`, structured `criteria` / canonical `criteria_sha` verification, `due` 3-way partitioning (`due_outcomes`, `scheduled_outcomes`, `unscheduled_outcomes`) with timezone/`--date` resolution and zero `"overdue"` phrasing, `schedule` ladder (`[1, 4, 14, 45]` days) and `update --auto-schedule`, failed `delayed-retrieval` downgrade (`needs-practice` + 1-day interval reset), `readiness` `bloom_warnings`, lock metadata (`pid`, `host`, `timestamp`) and `--break-lock` guards, `migrate` (`course_id` + `min_helper_version`), non-blocking secret-pattern warnings on `attempts[].answer`, `init` skill-folder refusal and git working-tree warning, `preferences.confidence_prompts`/`timezone` validation, `assets/state.schema.json` structural validity, and simulated replacement failure preserving the previous file.

Extraction fixtures cover text, Markdown headings and fenced code, DOCX paragraph/table ordering, PDF text and file page boundaries, PDF page labels, low-text warnings, absent optional PDF support, missing/unsupported files, malformed DOCX, parser resource limits (`MAX_FILE_BYTES`, DOCX uncompressed size/styles/compression-ratio zip-bomb guards, XML `<!DOCTYPE`/`<!ENTITY>` rejection, `MAX_PDF_PAGES`, `MAX_EXTRACTED_BLOCKS`, `MAX_EXTRACTED_CHARS`, `MAX_STDOUT_CHARS`), `--out` compact summary mode, per-block `block_sha256` hashes, injection-pattern flagging, and CLI error handling. The PDF fixtures cover a small two-page PDF (one text page, one blank page) plus page-cap unit testing; this does not validate OCR, real 2,000-page PDFs, or arbitrary real-world PDF layout.

Run the checks from the package's parent directory:

```powershell
$env:PYTHONPATH = 'D:\help-me-learn\.validation-deps'
python -B -m unittest discover -s help-me-learn/tests -v
python -B scripts/doc_lint.py
```

These are local developer paths, not required installation paths (`scripts/doc_lint.py` and `evals/behavioral-evals.md` live at the repository root outside the distributable `help-me-learn/` folder). The skill helpers read/write UTF-8 explicitly.

## Implementation and reference coverage

Reference docs were reorganized for lower context cost and single-source-of-truth rules (`persistence.md`, `state-commands.md`, `state-fields.md`, `readiness-repair-due.md`, `extraction-schema.md`, plus `assets/state.schema.json`), alongside the 59 helper tests.

| Scope | Verification |
| --- | --- |
| Assessment generation | Separate generation reference covers `E`/`A`/`T`/`W` and interleaved contrast (`I`) patterns, `<= 3` outcomes/chapter coverage, prepared `criteria`, anti-priming, and domain examples. Linked from `SKILL.md` and `assessment.md`. |
| Persistence & state schema | `persistence.md`, `state-commands.md`, `state-fields.md`, and `assets/state.schema.json` define Mode A/B/stateless decisions, safe locations (`~/.help-me-learn/<course-slug>/`), `course_id` binding, `migrate`, `show` redaction (`--include-keys`), `criteria`/`criteria_sha`, B3 evidence matrix, `--break-lock` metadata recovery, `init` git/skill guards, and secret-scan warnings—verified by unit tests. |
| Readiness & Bloom | Tests cover all 4 evidence statuses, omitted/empty dependencies, shared and transitive prerequisites, invalid references, self/long cycles, unknown chapters, a 1,101-outcome graph without recursion failure, and `bloom_warnings` on higher-order outcomes (`analyze`/`evaluate`/`create`). |
| Repair | Tests verify chapter/owner alignment, collision-free draft IDs, valid `repair` attempts, no-gap behavior, and read-only CLI output preserving original files. |
| Due queue & scheduling | Tests verify the 3-way partition (`due_outcomes`, `scheduled_outcomes`, `unscheduled_outcomes`), timezone/`--date` resolution, zero `"overdue"` phrasing, deterministic `[1, 4, 14, 45]`-day `schedule` / `--auto-schedule` ladder (`1` day on help/fail), and failed `delayed-retrieval` downgrade + validation. |
| Extraction & safety | Tests cover format 1.0 `records` and format 1.1 `extracted_blocks` (`heading_path`, `block_sha256`), DOCX style inheritance/tables, PDF page labels and low-text warnings, `--out` summary mode, stdout cap, file/block/char/PDF-page caps, DOCX zip-bomb/compression guards, XML DTD/ENTITY rejection, and block-level `untrusted_directive_pattern` flagging. |
| MCP resilience | Author-reviewed outcome-based mutation protocol (`confirmed saved`, `confirmed failed`, `unknown`, `not attempted`), `2 creates + 1 existence check` drawing budget, remote MCP egress rules, and no automatic Obsidian write retries. No live timeout, cancellation, retry, note-write, or diagram-export experiment was performed. |

### Reconciliations and design choices

- Extraction format 1.0 preserves the legacy `records` contract; format 1.1 adds `extracted_blocks` (with `block_sha256`) and `metadata` without removing `records`. PDF blocks are pages; DOCX gets body locators, not invented lines. OCR confidence and image descriptions remain unimplemented.
- A numerator can be zero. Question-generation examples correct that misconception and do not infer outcome coverage from question count; chapters cap at `<= 3` outcomes and reviews state explicit coverage (`Assessed: X/Y outcomes; application evidence for Z/Y.`).
- `demonstrated-with-help` is a readiness gap; this report does not prevent the learner from proceeding. Repair questions target the original outcome's chapter, preserving existing state validation.
- DOCX hierarchy reads stored style names, inheritance, and outline levels directly with the standard library, avoiding an extra `python-docx` dependency.
- Drawing retries are bounded (`2 creates + 1 existence check`), while Obsidian keeps the stricter rule: no automatic note-write retries. Unknown completion stays `unknown`.
- A stale derived note is normal in Mode A (JSON). Substantive disagreement (`course_id` or revision mismatch) is resolved with the learner before changing authority; existing notes are not archived silently.

### Result

All **59 tests** passed with PDF support enabled (`Ran 59 tests` on `2026-12-03`). Relative links, heading anchors, enum consistency, and word budgets are checked separately from helper unit tests. MCP mutation rules and persistence policy are agent instructions rather than an implemented transport wrapper. Existing version 1 state files remain valid (`migrate` adds `course_id` and `min_helper_version` idempotently); `repair` and `delayed-retrieval` `result` validation apply under helper `1.2.0`.

## Original instructional walkthroughs

The following are author-reviewed example interactions, not independent model evaluations or live tests in three CLI products.

### Topic only, five minutes

Learner: “Teach me fractions. I have five minutes.”

Suitable first turn: “We'll start with what a fraction means. The roadmap is meaning, comparison, then addition; today we'll do the first small part. In 3/4, the whole is divided into four equal pieces and we take three. If a pizza has eight equal slices and you take three, what fraction did you take?”

Review: Gives a labeled small scope, compact roadmap, example, and one action without a profile questionnaire. It does not teach all chapters in one turn.

### Mixed answers and an alternative solution

Chapter set: identify the denominator's role, add 1/2 + 1/3, and compare 3/4 with 2/3. Learner answers: “number of equal pieces,” “2/5 by adding tops and bottoms,” and “3/4 because .75 is greater than .666 repeating.”

Suitable review: Credit the first answer. Explain why the second needs common-sized pieces: 3/6 + 2/6 = 5/6, then give a fresh retry. Credit the decimal comparison as a valid alternative, without requiring the answer key's cross-multiplication method. Mark addition needs-practice while keeping separate evidence for the other outcomes.

Review: Feedback targets an actual error and does not penalize a correct alternative method or generalize one gap to the whole topic.

### Scanned resource or inaccessible URL

Suitable response: “I couldn't read the figure on file page 2. Please provide its labels or a readable copy of that page. We can continue with the readable definition on page 1.” For an inaccessible URL with no other source, identify the access failure and offer general introductory teaching clearly labeled as such.

Review: No invented figure description or claim of complete source coverage. Low extracted text remains a flag for inspection, not proof that a page is blank.

### Resume after a break

Saved position: chapter c1, unit u1, question q1, paused, hint already given. Suitable response: “You paused on adding fractions. The hint was to use equal-sized pieces. What common denominator could you use for 1/2 and 1/3?”

Review: Resumes the pending question with assistance visible, offers a small retrieval step, and does not erase prior history or claim this is an unassisted attempt. The state round-trip for this case is also tested automatically.

### Text-only host

Learner asks for an interactive comparison of fractions, but no browser, scripts, or file writes are available. Suitable fallback: explain equivalent fractions with a small text table and ask the learner to predict one comparison. End a pause with a copyable resume note that includes position, question, assistance, and next action.

Review: The same learning relationship remains available without a visual renderer. No false claim of saved files, persistent memory, or automatic reminders.

## Limits

### Earlier optional MCP update

Added Excalidraw and Obsidian reference workflows, an Obsidian course-home template, and practical usage prompts. Excalidraw tool discovery and its read-only `read_me` call succeeded in this session. Diagram creation, exports, and Obsidian writes were not live-tested; no Obsidian MCP tools were exposed. This update configures skill behavior, not host connections.

The skill validator passed after this update. All relative Markdown links and heading anchors resolved, and the new template's YAML parsed successfully. The earlier 16-test result applies to the unchanged Python helpers; that suite was not repeated for this documentation/template update.

Author review covered four integration cases: missing tools continue in text; an Excalidraw checkpoint without export is not reported as a vault file; an Obsidian timeout triggers read-back before another write; and a stale note summary is reconciled against the authoritative state revision. These are instructional checks, not live server tests. No Python helpers changed in this update.

Automatic skill discovery and live behavioral multi-agent evaluations in Codex CLI, OpenCode, and Claude Code have not been run (see the repository-level specification in `evals/behavioral-evals.md` outside this folder). Live MCP integrations (Excalidraw exports and Obsidian vault writes), OCR, and real 2,000-page or complex real-world PDF layouts have not been live-tested. No clinical effectiveness claim is made. General visualizer guidance is included, but no reusable HTML visualizer or OCR engine is bundled. Host browsing and image inspection require host capabilities. User-source documents remain unchanged.
