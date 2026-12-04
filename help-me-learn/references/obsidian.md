# Optional Obsidian MCP integration

Use Obsidian as the learner's study record when requested, reading and writing through the connected server's documented tools. Choose persistence mode once per course using [persistence choices](persistence.md).

## Establish and scope the destination

Use the learner's confirmed vault and course folder (`Learning/<course>/`). If more than one vault is possible or no destination is known, ask before dependent writes while continuing to teach in chat. Confirm access with a bounded list or read rather than scanning the entire vault.

Enforce strict vault scoping on every path:

- Write only under the confirmed `Learning/<course>/` folder; never touch notes outside it.
- Reject `..` traversal segments and absolute paths when constructing vault note or attachment paths.
- Discover supported read, create, patch, search, attachment, and UI operations; keep API keys in host settings, never in notes or prompts.

## Minimal course structure

Adapt to an existing course layout. For a new course, create only files needed now:

```text
Learning/<course>/
  Start.md
  Chapters/01 - <chapter>.md
  Reviews/01 - <chapter> - <review-id>.md
  Diagrams/<actual-exported-file>
```

- `Start.md` uses [the course-home template](../assets/obsidian-course.md) and stores `course_id`, goal, compact roadmap, position, next action, and verified links. In Mode A (JSON authoritative), keep only the Mode A metadata block (`canonical_source: json`, `course_id`, `state_location`, `state_revision`, `last_synced`) and derive progress from `state.json`. In Mode B (`Start.md` authoritative), maintain the Mode B metadata (`canonical_source: notes`, `course_id`, `note_revision`, `last_updated`) and the explicit resume block.
- Chapter notes use [chapter](../assets/chapter.md) for outcomes, source locators, examples, and learner notes.
- Review notes use [answer review](../assets/answer-review.md) for submitted answers, feedback, assistance, and fresh retries. Keep unrevealed answer keys out of learner-facing notes (folded callouts are not hidden storage).
- Trim unused template scaffolding before saving and preserve existing user properties, tags, and headings.

Use vault-relative wikilinks to verified targets with the course path (for example, `[[Learning/Fractions/Chapters/01 - Equal pieces|Equal pieces]]`), embed existing images with `![[Learning/Fractions/Diagrams/equal-pieces.png]]` alongside a text explanation, and use standard Markdown links for external sources. Link only files verified to exist.

## Safe updates and sequential writes

Follow [integration resilience](integration-resilience.md) before any vault write:

1. Read the target note immediately before updating. Prefer heading/block patches that preserve unrelated content; if only full replacement exists, merge into freshly read content using version checks when supported. If concurrent edits cannot be checked, write a separate update note instead of risking learner edits.
2. Locate existing notes via stable `course_id`, chapter IDs, and review IDs before creating a new file.
3. Follow the sequential write order and **no automatic Obsidian write retries** policy in [integration resilience](integration-resilience.md) (in Mode A: save `state.json` via [state commands](state-commands.md) first, then primary review note, then `Start.md` summary; stop dependent writes on any failure or unknown result).
4. Verify content via read-back (and reading view when available; otherwise disclose that rendering was not checked) and report exact persistence state (`confirmed saved`, `confirmed failed`, `unknown`, or `not attempted`).

## Excalidraw handoff and fallback

Connecting both Obsidian and Excalidraw MCP servers does not synchronize scenes automatically. Export via a supported image/attachment write inside `Learning/<course>/Diagrams/` with a text explanation, or link a real returned URL (otherwise mark the diagram session-only).

If the vault is unavailable, continue teaching in chat and produce a copyable draft (or save to an authorized local fallback) clearly labeled unsynced with its intended `Learning/<course>/` destination.
