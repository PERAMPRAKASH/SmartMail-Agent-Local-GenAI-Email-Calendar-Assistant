# MailPilot Pro v6

A clean local Gmail AI agent with a FastAPI backend and responsive web application. It replaces the previous Streamlit project instead of patching it.

## Implemented mail-agent workflows

1. Read and understand messages immediately.
2. Generate three replies and a complete draft on demand.
3. Summarize complete Gmail threads.
4. Prioritize messages using an explainable urgency score.
5. Categorize HR, finance, meetings, support, jobs, security and promotions.
6. Detect phishing using SPF, DKIM, DMARC, links, domains and attachments.
7. Download and extract PDF, DOCX, XLSX, PPTX, CSV, text and optional OCR attachments.
8. Check Google Calendar availability and create events with approval.
9. Detect sent messages that need follow-up.
10. Translate email content.
11. Extract tasks and deadlines.
12. Search semantically and ask questions over indexed messages.
13. Create forwarding drafts and automation rules.
14. Detect sentiment.
15. Apply workflows: label, archive, task, forwarding draft and webhook actions.

Sending email is disabled by default. Auto-forward creates a draft, not a sent message.

## Performance architecture

- Gmail polling returns instant deterministic analysis.
- Ollama enrichment, embeddings and attachment analysis happen in background jobs.
- The browser calls a JSON API and does not rerun the entire Python application.
- One command starts the backend, workers and UI.

## True push versus local polling

The default local version checks Gmail every 20 seconds. True Gmail push requires Google Cloud Pub/Sub and a publicly reachable HTTPS endpoint. Polling is used because it works on a normal Windows computer without exposing it to the internet.
