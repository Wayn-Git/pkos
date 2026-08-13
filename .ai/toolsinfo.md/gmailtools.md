# Gmail MCP Connector — Tool Reference

Base: Gmail REST-style MCP server. All calls operate on the authenticated user's mailbox; IDs (message/thread/label/draft) are opaque strings returned by other calls — always resolve IDs via search/list before mutating.

---

## Read Tools

### `search_threads`
Query the inbox using Gmail's native search syntax.
- **Params:** `query` (Gmail operators), `pageSize` (≤50), `pageToken`, `view` (`THREAD_VIEW_MINIMAL` default | `THREAD_VIEW_METADATA_ONLY`), `includeTrash`
- **Query operators:** `from:`, `to:`, `subject:`, `after:`/`before:`, `newer_than:`/`older_than:`, `has:attachment`, `is:unread/starred/important`, `label:<id>`, `in:inbox/sent/trash`, boolean `AND`/`OR`/`-`, grouping `()`
- **Efficiency:** Returns lightweight previews (subject, sender, snippet, date, labels) — not full bodies. Use `METADATA_ONLY` when body/snippet isn't needed. Paginate instead of pulling entire mailbox.

### `get_thread`
Fetch full content of one thread by `threadId`.
- **Params:** `messageFormat` — `MINIMAL` (snippet+headers) | `METADATA_ONLY` | `PLAIN_TEXT` (recommended default) | `FULL_CONTENT` (adds HTML body + attachments)
- **Efficiency:** Default to `PLAIN_TEXT`; only request `FULL_CONTENT` when HTML rendering or attachments are actually required — avoids shipping large HTML payloads.

### `get_message`
Fetch a single message (not full thread) by `messageId`. Same `messageFormat` options as above.
- **Use when:** you need one message's detail, not the whole conversation — cheaper than `get_thread` for that case.

### `list_drafts`
List saved drafts.
- **Params:** `query`, `pageSize` (≤50), `pageToken`, `view` (`DRAFT_VIEW_METADATA_ONLY` default | `DRAFT_VIEW_FULL`)
- **Efficiency:** Metadata-only by default; fetch full body only for drafts you intend to show/edit.

### `list_labels`
Returns all labels + their IDs. Cheap, cache-worthy call — required before any label-based mutation since tools accept `labelId`, not display names.

---

## Write Tools

### `create_draft`
Creates a new draft. `to/cc/bcc` (plain addresses only), `subject`, `body`/`htmlBody`, `attachments` (base64, ≤25MB total), `replyToMessageId` (auto-threads as a reply).
- **Efficiency:** Large files → upload to Drive first, link in body, instead of inline attachment.

### `update_draft`
Same fields as `create_draft` + required `draftId`. Partial updates — only pass fields you're changing.

---

## Label Management

### `create_label` / `update_label` / `delete_label`
Create/rename/recolor/delete labels. `create_label` auto-creates parent labels for nested names (`Projects/Alpha/Sprint-1`) unless `autoCreateParentLabels: false`.

### `label_message` / `unlabel_message`
Add/remove one or more `labelIds` on a single message. Accepts system labels (`INBOX`, `UNREAD`, `STARRED`, `IMPORTANT`) or custom label IDs.

### `label_thread` / `unlabel_thread`
Same as above but applies to every message in a thread (incl. future replies).

**Efficiency rule:** Operate on `_thread` variants when you want the change to persist across the whole conversation; use `_message` variants for surgical single-email changes.

---

## Sensitive State (Trash / Spam)

### `apply_sensitive_message_label` / `apply_sensitive_thread_label`
Single tool to move to Trash **or** mark Spam (`labelOption: TRASH | SPAM`) — preferred over separate trash/spam calls when both are equivalent options for your use case.

### `trash_message` / `untrash_message` / `trash_thread` / `untrash_thread`
Direct trash/restore, no label option needed.

### `mark_message_spam` / `unmark_message_spam` / `mark_thread_spam` / `unmark_thread_spam`
Direct spam toggle.

**Efficiency rule:** Resolve ID via `search_threads` first (1 call) → act directly on that ID (1 call). Never scan-and-mutate in a loop without narrowing the query first.

---

## Implementation Pattern

```
1. list_labels          → cache label name→ID map (once per session)
2. search_threads(query) → get candidate IDs (metadata-only view)
3. get_thread(id, PLAIN_TEXT) → only for threads you must read in full
4. mutate (label/trash/spam/draft) → act directly on resolved IDs
```

**Core efficiency principles:**
- Prefer narrow `query` strings over broad pulls + client-side filtering.
- Default to metadata/plain-text views; escalate to full content only on demand.
- Resolve label IDs once, reuse across calls.
- Paginate (`pageToken`) rather than requesting max page sizes speculatively.