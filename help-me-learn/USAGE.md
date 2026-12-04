# Use help-me-learn

Keep this entire folder together. In an agent that can read local Markdown, use a request such as:

```text
Read D:/help-me-learn/help-me-learn/SKILL.md and follow it for this learning session.
I want to learn fractions. I have 10 minutes and want to add unlike fractions.
Save my progress in ~/.help-me-learn/fractions/state.json when file access is available.
```

Replace the topic and paths with your own (keep learner state outside this skill folder and outside git repositories unless explicitly confirmed). You can also provide PDFs, articles, documentation, documents, diagrams, or charts. With no file reader, paste the skill instructions and supply any referenced guidance needed for the task. The agent can teach in plain text without running helpers.

The shared skill uses only Markdown, relative resource links, and basic name/description frontmatter. Codex CLI, OpenCode, and Claude Code installation/discovery behavior has not been tested here. This package makes no claim of automatic discovery or identical capabilities across those hosts. Explicit local-file loading requires a host with that capability.

## Optional helpers

For optional MCP workflows and a ready-to-copy starting prompt, see [Using the integrations and studying effectively](#using-the-integrations-and-studying-effectively).

- `scripts/session_state.py`: initialize, inspect, validate, migrate, and atomically update JSON progress (`init`, `show [--include-keys]`, `validate`, `update [--auto-schedule] [--break-lock]`, `unlock [--break-lock]`, `migrate`), check declared prerequisites and `bloom_warnings` with `readiness`, suggest generic gap questions with `repair --generate`, partition items with `due`, and compute spaced-retrieval review dates deterministically with `schedule` (or `update --auto-schedule`). `readiness`, `repair`, and `due` are read-only. Python 3.10+ standard library only; see [state commands](references/state-commands.md), [state fields](references/state-fields.md), [readiness, repair, and due](references/readiness-repair-due.md), and the [state JSON Schema](assets/state.schema.json) fallback.
- `scripts/extract_resource.py`: local UTF-8 text/Markdown and DOCX extraction with the standard library. Pass `--out <json-path>` to write the full extract to disk and print a compact summary (`status`, `source_id`, `total_blocks`, `warnings`, `output_path`) so large documents do not flood context. Enforces input file-size, DOCX archive-size/compression-ratio, XML DTD/entity, PDF page, and extracted block/character limits, and emits per-block `block_sha256` hashes. PDF extraction requires optional `pypdf`. See [source handling](references/resources-and-visuals.md) and [extraction schema](references/extraction-schema.md).

Example helper commands (replace the paths and chapter ID with your course's values):

```text
python <skill>/scripts/session_state.py show <learner>/state.json
python <skill>/scripts/session_state.py show <learner>/state.json --include-keys
python <skill>/scripts/session_state.py migrate <learner>/state.json
python <skill>/scripts/session_state.py readiness <learner>/state.json --chapter ch2
python <skill>/scripts/session_state.py repair <learner>/state.json --chapter ch2 --generate
python <skill>/scripts/session_state.py due <learner>/state.json
python <skill>/scripts/session_state.py schedule <learner>/state.json
python <skill>/scripts/session_state.py update <learner>/state.json --from <learner>/candidate.json --auto-schedule
python <skill>/scripts/session_state.py update <learner>/state.json --from <learner>/candidate.json --break-lock
python <skill>/scripts/extract_resource.py <local-file> --source-id s1 --out <learner>/s1.json
```

`show` redacts question `criteria`, `answer`, and `key` fields as `"[REDACTED]"` by default; pass `--include-keys` only when inspecting keys internally without exposing them to the learner. `readiness` reports gaps (including prerequisites demonstrated only with help) and `bloom_warnings` when higher-order outcomes depend on prerequisites below `apply`; the learner can still continue. `due` partitions every outcome with evidence into `due_outcomes` (framed as ready for a refresher), `scheduled_outcomes`, and `unscheduled_outcomes`; `schedule` and `update --auto-schedule` compute `next_review_date` using the `[1, 4, 14, 45]`-day ladder (`1` day on help or fail). `migrate` upgrades existing v1 state files with `course_id` and `min_helper_version`. `--break-lock` (with `unlock` or `update`) clears a stale `.lock` only after the age threshold and once the recorded local writer PID is no longer active. Repair output contains generic drafts for agent review; it does not save questions or grade answers. Extraction format 1.1 adds `extracted_blocks` (with heading paths and `block_sha256`) while preserving existing `records` consumers.

If PDF extraction is needed and installation is permitted, install `pypdf` in the Python environment used to run the helper. Browsing, OCR, chart inspection, and HTML rendering depend on the host. The skill gives fallbacks rather than requiring them.

Reusable output templates live in `assets/`; agent guidance lives in `references/`. A generic HTML visualizer and flashcard exporter are intentionally deferred until an actual lesson needs them. The agent can create a focused visualizer from the documented guidance without a universal template.

## Development checks

From this package's parent directory:

```text
$env:PYTHONPATH = '.validation-deps'
python -B -m unittest discover -s help-me-learn/tests -v
```

PDF integration tests skip if `pypdf` is absent. [Validation notes](VALIDATION.md) distinguish automated checks from instructional walkthroughs and untested host integrations.

## Using the integrations and studying effectively

The skill includes [Excalidraw guidance](references/excalidraw.md), [Obsidian guidance](references/obsidian.md), and an [Obsidian course-home template](assets/obsidian-course.md). MCP servers must be connected in the agent you are using. Installing this skill does not configure those connections.

Before the first persistent save (at a natural pause, not Turn 1), select [one authoritative progress record](references/persistence.md): Mode A (`state.json` under `~/.help-me-learn/<course-slug>/` or a confirmed non-repo folder, with derived notes), Mode B (`Start.md` with an explicit resume block), or a stateless copyable [resume note](assets/resume.md). Use the same choice on resume, bound by `course_id`. The [resilience guide](references/integration-resilience.md) defines the outcome-based mutation protocol (`confirmed saved`, `confirmed failed`, `unknown`, or `not attempted`), a `2 creates + 1 existence check` drawing budget, remote MCP egress authorization, and no automatic Obsidian write retries.

First, ask the agent to check the tools actually available. Excalidraw's [official MCP App](https://github.com/excalidraw/excalidraw-mcp) supports interactive diagrams in compatible hosts. Obsidian's [Local REST API with MCP](https://github.com/coddingtonbear/obsidian-local-rest-api) is a community option for vault access. Use each server's current instructions and your host's configuration format; do not copy another CLI's configuration blindly.

### Start with a concrete outcome

Copy this and replace the bracketed values. The vault folder is relative to your selected vault, not an absolute filesystem path:

```text
Read D:/help-me-learn/help-me-learn/SKILL.md and use it for this session.

Topic: [Python functions]
Goal: [Write and explain a function with parameters and a return value]
Starting level: [Beginner]
Time today: [15 minutes, adjustable]
Language: [English / Arabic / Arabic with English technical terms]
Resources: [One file path or URL, or use general introductory teaching]

Use connected Excalidraw MCP tools when a diagram makes the idea clearer.
Use connected Obsidian MCP tools to create and update this course's notes:
Vault: [my selected vault]
Course folder: Learning/Python Functions
Preserve unrelated notes. Check which integrations are available first.
If either is unavailable, continue in text and clearly identify unsaved work.

Teach one small unit at a time. Ask chapter questions one at a time.
Let me attempt them before showing solutions. Record hints as assistance.
At pause, save my exact position and one next action when possible.
```

If you have no vault selected yet, omit the Obsidian lines and begin in chat. Supply the destination when you want to save.

### A practical session routine

1. Choose one outcome and one primary source to begin. Add another resource when a specific gap needs it.
2. Work through one small unit. Explain or apply the idea yourself before asking for more material.
3. Use the diagram actively: predict an arrow's meaning, redraw the relationship, or explain what changes. Ask for simpler text if the picture distracts you.
4. Attempt the chapter questions in your own words. Ask for a hint when stuck; after feedback, try a fresh example.
5. Say “Pause and save my next action.” On return, request the saved course record and one retrieval check.

These are starting defaults, not a prescribed ADHD routine. Adjust the pace, language, difficulty, and amount of visual detail from actual experience. Save useful explanations and mistakes; avoid producing a large note collection before doing any practice.

### Useful requests during study

| Situation | Say |
| --- | --- |
| Too much information | “Only show the next small step.” |
| Explanation unclear | “Use a different example and check the prerequisite I may be missing.” |
| Want a diagram | “Draw this relationship in Excalidraw, then ask me to explain it.” |
| Ready for assessment | “Quiz me on this chapter without showing answers yet.” |
| Returning later | “Resume Learning/Python Functions/Start.md in my selected vault. Check the authoritative progress record and give me one recall question.” |

For a new agent or CLI, provide the skill path and the same saved course location. An old conversation or Excalidraw checkpoint alone is not portable memory. Use one agent at a time for the same course's progress to reduce conflicting updates.
