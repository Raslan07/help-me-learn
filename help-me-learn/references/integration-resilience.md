# Integration resilience: Mutation protocol, retries, fallbacks

Read before MCP writes or when an Excalidraw or Obsidian operation fails. These are behavioral limits for the agent, not networking code bundled with the skill.

## Mutation protocol

Apply this outcome-based protocol to every external MCP write or diagram creation:

1. **One attempt:** Issue a single write or creation call. Never start a duplicate mutation while an earlier call may still be in flight.
2. **One read-back check on ambiguity:** If the call returns an error or an inconclusive/ambiguous outcome, perform at most one bounded read-back or existence check (never a second write).
3. **Verify before retrying or falling back:**
   - **Confirmed present:** Use the verified note or diagram.
   - **Confirmed absent** (and no request remains in flight): Retry at most once only where policy permits (see Excalidraw vs. Obsidian rules below); otherwise fall back to text.
   - **Unknown** (or no read-back capability exists): Stop mutating and fall back to text with a copyable draft.
4. **Report exact state:** End with exactly one status (`confirmed saved`, `confirmed failed`, `unknown`, or `not attempted`) and the verified location or ID when available. Never quote durations you did not measure or claim `"saved"` without read-back confirmation.

## Obsidian: sequential writes, no automatic write retries

Obsidian note operations are not a multi-note transaction. Apply the stricter note policy: **no automatic Obsidian write retries** (one write attempt per note in an operation). After an ambiguous result, one read-back check may establish success; it is not another write. Authentication or permission failures get no retry; offer an explicit learner-requested retry later or a copyable draft.

1. In Mode A (JSON), confirm the local state save first. If it fails, stop dependent integration writes and retain the new work as a draft.
2. Write the primary note (such as an answer review) and verify intended content via read-back when needed.
3. Only after confirmed success, write secondary links or summaries one at a time. Stop dependent writes on any failure or unknown result.
4. If the primary note succeeded but a summary failed, report each result and the verified primary path. Keep the successful primary intact without creating duplicate reviews.

In Mode B (`Start.md`), a primary review may save before `Start.md`; if `Start.md` then fails, the review is durable while the resume record is stale—report both states explicitly.

## Excalidraw: drawing budget and edits

Maximum drawing budget per diagram: **2 creates + 1 existence check**, never three creates. Do not bypass this budget by calling an alternate tool for the same mutation. Authentication errors get no retry; honor server rate-limit/retry-after signals by falling back to text.

Before editing an existing scene, read or restore the latest scene first. If unavailable, keep the existing scene untouched rather than overwriting from a stale local description; create a clearly identified new diagram only within the learner's request. Merge learner edits when saving, and apply the mutation protocol above. Never call an element description an exported scene file.

## Remote MCP egress and privacy

- Distinguish local MCP servers from remote servers. Name any remote MCP server and obtain learner authorization once before the first send.
- Send only the minimal conceptual nodes or labels needed for a drawing. Never send learner answers, pasted credentials, or private source extracts to a remote drawing server.

## Failure messages and next step

| Outcome | Learner-facing message and action |
| --- | --- |
| Ambiguous / unknown completion | "I couldn't confirm whether that saved (`unknown`). Here is the explanation/draft in text." |
| Authentication / permission denied | "Connection was denied (`confirmed failed`). Check host settings for credentials; your draft is below." |
| Not found | "Target note or scene wasn't found." Verify the exact vault-relative path or ID; a missing note may be expected before creation. |
| Service / network unavailable | "The connection is unavailable (`not attempted` / `confirmed failed`). We'll continue in text." |
| Partial success | "Progress saved at `[actual path]`. Review saved at `[verified note path]`. Course-home update failed (`confirmed failed`); the resume note is stale." |

Keep setup troubleshooting separate from the lesson and end with one concrete learning action. For storage selection, follow [persistence choices](persistence.md); see [Excalidraw](excalidraw.md) and [Obsidian](obsidian.md) for integration mechanics.
