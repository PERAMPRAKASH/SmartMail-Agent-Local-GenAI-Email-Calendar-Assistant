# 🧠 SmartMail Agent
### Local GenAI Email & Calendar Assistant

**An AI-powered personal email assistant that understands your inbox, prioritizes important messages, extracts actionable tasks, and helps manage your schedule using locally hosted Large Language Models (LLMs).**

SmartMail Agent is a Python-based GenAI application built with FastAPI and Ollama. It combines rule-based email analysis, local LLM inference, embedding-based semantic search, and Google API integrations to transform traditional email management into an intelligent workflow.

The application processes unstructured email content, identifies important information, generates contextual responses, and connects email activities with Google Calendar.

---

## ✨ Key Features

### 📩 1. Intelligent Email Analysis
- **Email Classification:** Automatically categorizes emails into Jobs, HR, Finance, Meetings, Support, Security, Promotions, and other categories.
- **Urgency Detection:** Assigns explainable urgency scores and prioritizes emails into actionable decision lanes.
- **Sentiment Detection:** Identifies positive, neutral, urgent, and dissatisfied email content.
- **Email Summarization:** Generates concise summaries of emails and complete Gmail threads.
- **Task Extraction:** Identifies actionable requests, tasks, and potential deadlines.
- **Job Opportunity Matching:** Evaluates job-related emails against configured target roles and skills.
- **Smart Replies:** Generates contextual email reply suggestions.
- **Email Translation:** Supports email translation into a selected language.

### 🤖 2. Local GenAI Integration
- Integrates locally hosted LLMs through Ollama.
- Supports separate fast and deep models for different AI workloads.
- Uses structured JSON output for consistent email analysis.
- Generates contextual responses and summaries.
- Supports configurable inference timeouts and context length.
- Maintains immediate rule-based analysis while AI enrichment runs separately.

### 🔍 3. Semantic Search & Intelligent Retrieval
- Generates vector embeddings using locally hosted embedding models.
- Splits email content into smaller overlapping chunks.
- Stores embeddings for indexed email content.
- Performs semantic similarity matching using cosine similarity.
- Supports natural-language search across indexed emails.
- Retrieves relevant emails based on contextual meaning rather than exact keyword matching.

### 📎 4. Email Attachment Processing
- Supports document extraction from PDF, DOCX, XLSX, PPTX, CSV, and text files.
- Supports optional OCR-based text extraction.
- Makes extracted attachment content available for further email understanding and search workflows.

### 📅 5. Gmail & Google Calendar Integration
- Integrates Gmail API for retrieving and managing email messages.
- Supports marking emails as read, archiving, and applying labels.
- Generates reply and forwarding drafts.
- Integrates Google Calendar API for checking availability.
- Supports calendar event creation with attendees, descriptions, and locations.
- Extracts potential tasks and deadlines from email content.
- Identifies sent messages requiring follow-up.

### 🔐 6. Security & Controlled Actions
- Includes suspicious-link and phishing detection workflows.
- Evaluates available email authentication signals, domains, links, and attachments.
- Uses configurable Gmail action restrictions.
- Keeps email sending disabled by default unless explicitly enabled.
- Creates forwarding drafts instead of automatically sending forwarded emails.
- Supports user-controlled workflows for sensitive operations.

### ⚙️ 7. Email Automation
- Create configurable automation rules.
- Match emails using sender patterns, subject patterns, and categories.
- Configure priority boosts and automatic labels.
- Support archive, task creation, forwarding drafts, and webhook workflows.
- Manage email workflow states such as New, In Progress, Done, Snoozed, and Ignored.

---

## 🏗️ System Architecture

The application follows a modular architecture that separates API handling, email processing, AI inference, semantic retrieval, and background execution.

```text
                  ┌─────────────────────────┐
                  │      Web Interface      │
                  │   Responsive Dashboard │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │      FastAPI Backend    │
                  │       REST APIs         │
                  └────────────┬────────────┘
                               │
             ┌─────────────────┼──────────────────┐
             │                 │                  │
             ▼                 ▼                  ▼
      ┌─────────────┐  ┌────────────────┐  ┌──────────────┐
      │ Gmail API   │  │ Local AI       │  │ Google       │
      │ Integration │  │ Ollama         │  │ Calendar API │
      └─────────────┘  └───────┬────────┘  └──────────────┘
                               │
                    ┌──────────┴──────────┐
                    │                     │
                    ▼                     ▼
             ┌──────────────┐     ┌────────────────┐
             │ Embeddings & │     │ LLM-based      │
             │ Semantic     │     │ Email Analysis │
             │ Retrieval    │     │ & Generation   │
             └──────┬───────┘     └────────────────┘
                    │
                    ▼
             ┌──────────────┐
             │ NumPy-based  │
             │ Similarity   │
             │ Calculation  │
             └──────────────┘

                    ┌───────────────────┐
                    │ Database &        │
                    │ Background Jobs   │
                    └───────────────────┘
```

### Hybrid Email Processing

SmartMail Agent uses two complementary processing stages:

| Processing Stage | Responsibility |
|---|---|
| Instant Analysis | Rule-based classification, urgency scoring, sentiment detection, and initial task extraction |
| Deep AI Enrichment | Local LLM-based structured analysis, summarization, and contextual understanding |
| Semantic Indexing | Embedding generation, chunking, and storage |
| Semantic Retrieval | Cosine similarity-based matching of email embeddings |

This hybrid approach allows the application to provide immediate email insights without waiting for every LLM operation to finish.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| API Server | Uvicorn |
| Local LLM Runtime | Ollama |
| AI / GenAI | LLM-based classification, summarization, extraction |
| Embeddings | Ollama Embedding API |
| Vector Similarity | NumPy, Cosine Similarity |
| Email Integration | Gmail API |
| Calendar Integration | Google Calendar API |
| Authentication | Google OAuth 2.0 |
| Database | Application database module |
| Document Processing | PyMuPDF, python-docx, openpyxl, python-pptx |
| OCR | Tesseract, pytesseract |
| HTTP Requests | Requests |
| Version Control | Git & GitHub |

---

## 📂 Project Structure

```text
SmartMail-Agent/
│
├── .env.example
├── .gitignore
├── README.md
│
├── main.py                  # FastAPI application and REST endpoints
├── config.py                # Application configuration
├── db.py                    # Database operations and persistence
├── runtime.py               # Background processing and runtime
│
├── gmail_service.py         # Gmail API integration
├── google_auth.py           # Google OAuth authentication
├── calendar_service.py      # Google Calendar operations
│
├── ollama_service.py        # Local LLM and embedding API integration
├── intelligence.py          # Email classification and AI analysis
├── semantic.py              # Embedding-based semantic retrieval
├── attachments.py           # Email attachment extraction
│
├── security.py              # Email security analysis
├── automation.py            # Email automation workflows
│
├── first_run.py             # First-time initialization
├── check_setup.py            # Environment validation
├── smoke_test.py             # Application smoke testing
│
├── requirements.txt
│
├── setup_windows.bat
├── FIRST_RUN.bat
├── START_MAILPILOT.bat
└── CHECK.bat
```

---

## 🔌 REST API Endpoints

The FastAPI backend exposes JSON-based REST endpoints for frontend communication and application workflows.

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Check application and Ollama health |
| `/api/dashboard` | GET | Retrieve dashboard statistics and activity |
| `/api/emails` | GET | List and filter emails |
| `/api/emails/{email_id}` | GET | Retrieve individual email details |
| `/api/sync` | POST | Synchronize Gmail messages |
| `/api/emails/{email_id}/jobs/{kind}` | POST | Enqueue email processing jobs |
| `/api/ask` | POST | Submit natural-language questions |
| `/api/jobs/{job_id}` | GET | Retrieve background job status |
| `/api/search` | GET | Search emails semantically |
| `/api/tasks` | GET / POST | Retrieve and create tasks |
| `/api/rules` | GET / POST | Manage automation rules |
| `/api/calendar/availability` | POST | Check calendar availability |
| `/api/calendar/events` | POST | Create calendar events |
| `/api/followups` | GET | Retrieve follow-up activities |

Interactive API documentation is available through FastAPI's Swagger UI at:

```text
http://127.0.0.1:8000/docs
```

---

## ⚡ Performance & Background Processing

- Gmail polling performs immediate deterministic email analysis.
- LLM enrichment, embeddings, and attachment analysis are processed through background jobs.
- API requests return job identifiers for long-running operations.
- The frontend communicates with the backend through JSON REST APIs.
- Runtime management handles background workers and application lifecycle.
- Configurable timeouts help manage local LLM inference.

### Gmail Synchronization

The default local setup uses Gmail polling at 20-second intervals.

True Gmail Push Notifications require Google Cloud Pub/Sub and a publicly accessible HTTPS endpoint. Local polling is used by default so the application can run on a regular Windows computer without exposing a local server to the internet.

---

## 🔒 Privacy & Security

SmartMail Agent follows a local-first AI approach:

- AI inference and embedding generation are handled through locally hosted Ollama models.
- Google OAuth credentials and application settings are configured separately.
- Sensitive Gmail actions can be restricted through application configuration.
- Email sending is disabled by default.
- Forwarding workflows create drafts rather than automatically sending messages.

**Important:** Gmail and Google Calendar integrations still communicate with Google's services. Local LLM inference does not mean the entire application operates offline.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Ollama installed and running.
- Required local LLM and embedding models.
- Google Cloud project.
- Gmail API and Google Calendar API enabled.
- Google OAuth credentials.

### 1. Clone the Repository

```bash
git clone https://github.com/PERAMPRAKASH/SmartMail-Agent-Local-GenAI-Email-Calendar-Assistant.git

cd SmartMail-Agent-Local-GenAI-Email-Calendar-Assistant
```

### 2. Set Up the Environment

On Windows, run:

```bash
setup_windows.bat
```

### 3. Configure Environment Variables

Create your `.env` file using `.env.example` as a reference.

Configure the required Google API credentials, Ollama settings, model names, and application options.

Never commit actual credentials, access tokens, or secrets to GitHub.

### 4. Initialize the Application

Run:

```bash
FIRST_RUN.bat
```

This activates the virtual environment and executes the first-time initialization script.

### 5. Start the Application

Use the provided Windows startup launcher:

```bash
START_MAILPILOT.bat
```

Refer to the launcher and configuration files for the exact startup and model requirements.

---

## 🧪 Application Validation

The repository includes:

- `check_setup.py` – Environment and dependency validation.
- `smoke_test.py` – Application smoke testing.
- `CHECK.bat` – Windows setup validation launcher.

Run the supplied validation launcher:

```bash
CHECK.bat
```

---

## 🔮 Future Enhancements

- Improve semantic retrieval with advanced RAG techniques.
- Introduce more advanced document understanding.
- Support additional email providers.
- Add configurable LLM and embedding model selection.
- Improve automated testing and API integration coverage.
- Extend intelligent email automation with customizable workflows.
- Introduce advanced calendar scheduling recommendations.

---

## 👨‍💻 Author

**Prakash Peram**

B.Tech – Computer Science Engineering (AI & ML Specialization), 2025

- GitHub: [PERAMPRAKASH](https://github.com/PERAMPRAKASH)

---

### ⭐ Project Overview

SmartMail Agent demonstrates the practical implementation of:

- Generative AI with locally hosted LLMs.
- Hybrid rule-based and LLM-powered processing.
- Embeddings and cosine similarity-based semantic retrieval.
- FastAPI-based REST API development.
- Gmail and Google Calendar API integration.
- Background job processing.
- Email security and controlled automation.
- Modular Python application development.

**Built with Python, FastAPI, Ollama, and a focus on intelligent email automation.**
