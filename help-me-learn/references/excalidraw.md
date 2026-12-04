# Optional Excalidraw MCP integration

Use when a learner requests Excalidraw or a connected drawing tool can clarify the current concept. It complements the learning loop and is never required for a chapter.

## Capability check

Discover the actual connected tools first. Read the server's format/reference tool before the first drawing call if provided, and reuse that guidance within the session. Distinguish drawing creation, existing-scene editing, image inspection, export, and persistent storage: availability of one does not imply the others.

The [official Excalidraw MCP repository](https://github.com/excalidraw/excalidraw-mcp) documents interactive diagram rendering through MCP Apps, with remote and local options. Configuration belongs to the host, not this skill.

## Resilience and mutation budget

Follow [integration resilience](integration-resilience.md) before any write or remote send:

- Apply the outcome-based mutation protocol (budget: **2 creates + 1 existence check** per diagram) and report `confirmed saved`, `confirmed failed`, `unknown`, or `not attempted`.
- Read the latest scene before editing and preserve learner changes.
- Before sending to a remote Excalidraw MCP server, name the server, obtain learner authorization once, and send only minimal conceptual labels (never learner answers, credentials, or private source text).

## Draw for a learning outcome

1. Identify the relationship to explain (sequence, comparison, hierarchy, or cause and effect) anchored to one bounding focus question. Base it on inspected sources or label it as a conceptual example.
2. Start with `3–5` core nodes, target `<= 9` nodes per scene (chunk larger maps into separate linked scenes), and apply the 5-point check in [concept and process maps](resources-and-visuals.md#concept-and-process-maps). Prefer generous spacing, consistent color meaning, and a stable viewport.
3. Follow the connected server's element schema, maintain unique element IDs, and retain returned scene/checkpoint IDs for edits. Inspect the rendered result when the host supports it (checking clipping, contrast, inline labels, and source accuracy); disclose when visual inspection is unavailable.
4. Prefer having the learner construct or complete a partial map before revealing a reference scene; when interactive scene editing is unavailable, use the no-MCP text map protocol (`A --verb--> B`) in [concept and process maps](resources-and-visuals.md#concept-and-process-maps). Explain a revealed diagram briefly, then ask one prediction or reconstruction question. During assessment, draw the solution only after an attempt or help request, and record solution-revealing diagrams as assistance.

A drawing is not a functioning simulation; claim interactive controls or calculations only when implemented and verified.

## Updates and persistence

Read or restore the latest scene/checkpoint before targeted edits. If the current scene cannot be retrieved, keep it untouched rather than overwriting from a stale local description; create a clearly identified new diagram only within the learner's request.

A checkpoint identifies tool state rather than a portable vault file or share link. Report exported or saved files only after the export/write succeeds, and never rename raw `.excalidraw` JSON to `.excalidraw.md` assuming Obsidian plugin compatibility.

When saving to Obsidian, follow [Obsidian integration](obsidian.md): use a supported export format, save the attachment inside the confirmed course folder, and link the verified path. Otherwise save the text explanation plus any real returned link, or mark the diagram session-only.

## Fallback

If drawing tools are absent or fail after the mutation budget, deliver the explanation using Mermaid, ASCII, or a short table and state the exact persistence outcome.
