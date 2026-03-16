# Frontend Changes — My NotebookLM

## Overview
Built a complete frontend for a personal RAG engine. The UI handles three states: empty (upload prompt), uploading (processing indicator), and ready (summary + chat).

## Files Created

### `frontend/index.html`
- Three stacked sections controlled by JS: `#uploadSection`, `#summarySection`, `#chatSection`
- Upload zone with drag-and-drop support and a hidden `<input type="file">` (accepts `.pdf`, `.pptx`, `.docx`, `.doc`)
- Summary panel using a native `<details>/<summary>` collapsible with doc name badge and "Replace document" button
- Chat section with scrollable message thread and send button
- Theme toggle button (fixed top-right, moon/sun SVG icons)
- `marked.js` CDN for markdown rendering in assistant messages

### `frontend/style.css`
- CSS custom properties for dark (default) and light themes via `[data-theme]` attribute
- `.upload-zone` — dashed border, hover/drag-over highlight, pointer cursor
- `.spinner` — CSS keyframe animation for upload processing state
- `.doc-badge` — pill badge showing the uploaded filename
- `.summary-section` — card container for the document summary
- `.chat-section { flex: 1 }` — chat area expands to fill remaining viewport height
- `.message.user` / `.message.assistant` — right/left aligned chat bubbles
- `.source-badge` — small pill tags showing which passages Claude cited
- `.loading-dot` — three-dot bounce animation while waiting for AI response
- Responsive breakpoints at 600px

### `frontend/script.js`
- **Three UI states**: `empty` → upload zone visible; `uploading` → spinner + disabled inputs; `ready` → summary + chat visible
- `handleFileSelected(file)` — client-side extension validation, `POST /api/upload` with `FormData`, renders summary on success
- `displaySummary(markdown, docName)` — renders Claude's summary via `marked.parse()` into `#summaryText`
- `showChatSection()` / `showUploadZone()` — toggle section visibility
- `sendMessage()` — `POST /api/chat`, renders answer as markdown with source badges, maintains `currentSessionId`
- `checkExistingDocument()` — `GET /api/status` on page load to restore state after browser refresh
- `addMessage(content, type, sources)` — creates message bubbles; assistant messages render markdown, user messages are text-escaped
- `createLoadingMessage()` — animated three-dot loading indicator
- Theme toggle — reads/writes `localStorage('theme')`, sets `data-theme` on `<body>` and `<html>`

## Infographic Feature (added)

### `frontend/index.html`
- Added **"Generate Infographic"** button (`.btn-infographic`) next to the doc badge in the summary header
- Added infographic modal (`#infographicModal`) with a card container and close button (`#closeModal`)

### `frontend/style.css`
- `.btn-infographic` — blue pill button with icon, hover/disabled states
- `.summary-actions` — flex row grouping the infographic + replace buttons
- `.modal-overlay` — fixed fullscreen overlay with blur backdrop
- `.modal-card` — scrollable centered card (max 700px)
- `.modal-close` — absolute-positioned × button
- `.infographic-header` — centered title, type badge, topic subtitle
- `.infographic-type-badge` — pill label (e.g. "Research Paper")
- `.infographic-themes` — 3-column CSS grid; collapses to 1 column on mobile
- `.theme-card` — individual theme card with emoji, title, description
- `.fact-item` / `.fact-number` — numbered list with blue circle badges
- `.infographic-takeaway` — blue left-border callout block
- `.infographic-loading` — centered loading/error state

### `frontend/script.js`
- Added DOM refs: `infographicBtn`, `infographicModal`, `infographicContent`, `closeModal`
- `generateInfographic()` — shows modal with spinner, calls `GET /api/infographic`, renders result
- `renderInfographic(data)` — builds infographic HTML from `{title, document_type, main_topic, key_themes, key_facts, takeaway}`
- `closeInfographicModal()` — hides modal
- Modal closes on: × button click, overlay click, Escape key

## API Endpoints Consumed
| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/upload` | Upload document, receive summary + chunk count |
| POST | `/api/chat` | Send question, receive answer + sources + session_id |
| GET | `/api/status` | Check if document is loaded (page refresh recovery) |
| GET | `/api/infographic` | Generate structured infographic data from document |
