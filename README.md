# 🧠 SmartMail Agent – Local GenAI Email & Calendar Assistant

**An intelligent, privacy-focused email assistant powered by locally hosted LLMs, designed to automate email understanding, prioritization, task extraction, and calendar management.**

SmartMail Agent is a Python-based GenAI application that transforms a traditional Gmail inbox into an intelligent workspace. It uses locally hosted Large Language Models (LLMs), embeddings, and REST APIs to understand unstructured email content, identify important information, and assist users with everyday email and scheduling tasks.

The application combines AI-powered email intelligence with human-in-the-loop authorization, ensuring that important actions remain under user control.

---

## ✨ Key Features

### 📩 Intelligent Email Processing
- **Email Classification:** Automatically categorizes emails into HR, Finance, Jobs, Meetings, Support, Security, Promotions, and other categories.
- **Urgency Detection:** Identifies high-priority emails using explainable urgency scoring.
- **Sentiment Analysis:** Detects the emotional tone and sentiment of email content.
- **Email Summarization:** Generates concise summaries of individual emails and complete Gmail threads.
- **Task & Deadline Extraction:** Extracts actionable tasks, important dates, and deadlines from unstructured email content.
- **Smart Reply Generation:** Generates contextual reply suggestions and complete email drafts.
- **Email Translation:** Translates email content into different languages.

### 🔍 Semantic Search & RAG
- Generates embeddings for email content to enable semantic search.
- Supports natural-language queries across indexed inbox messages.
- Enables question answering over indexed emails and supported attachments.
- Extracts information from PDF, DOCX, XLSX, PPTX, CSV, and text attachments, with optional OCR support.

### 📅 Gmail & Google Calendar Integration
- Integrates with Gmail API to retrieve and process email messages.
- Integrates with Google Calendar API to check availability and create calendar events.
- Converts extracted tasks and deadlines into actionable reminders.
- Supports calendar event creation with explicit user approval.
- Identifies sent emails that require follow-up.

### 🔐 Security & Human-in-the-Loop
- Suspicious-link and phishing detection using email authentication signals, domains, URLs, and attachment analysis.
- Evaluates SPF, DKIM, and DMARC information where available.
- Requires user authorization before executing sensitive email and calendar actions.
- Email forwarding generates drafts instead of automatically sending messages.
- Email sending is disabled by default to prevent unintended actions.

### ⚙️ Email Automation
- Create forwarding drafts and automation rules.
- Apply workflows such as labeling, archiving, task creation, and webhook actions.
- Organize inbox messages using configurable workflows.

### 🧪 API Development & Testing
- Built RESTful APIs using FastAPI.
- Uses JSON-based communication between the frontend and backend.
- Implements unit tests using pytest to validate API endpoints and classification logic.
- Uses GitHub Copilot for AI-assisted development, debugging, and code improvement.

---

## 🏗️ System Architecture

SmartMail Agent follows a modular architecture that separates email processing, AI inference, background execution, and user interaction.

```text
                ┌──────────────────────────┐
                │       User Interface     │
                │    Responsive Web App    │
                └────────────┬─────────────┘
                             │
                             ▼
                ┌──────────────────────────┐
                │       FastAPI Backend    │
                │       REST Endpoints     │
                └────────────┬─────────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
       ┌────────────┐ ┌────────────┐ ┌──────────────┐
       │ Gmail API  │ │ Local LLM  │ │ Google       │
       │ Integration│ │ (Ollama)   │ │ Calendar API │
       └────────────┘ └─────┬──────┘ └──────────────┘
                            │
                 ┌──────────┴──────────┐
                 ▼                     ▼
          ┌──────────────┐     ┌────────────────┐
          │ Embeddings & │     │ Email Analysis │
          │ Semantic     │     │ Classification │
          │ Search       │     │ Summarization  │
          └──────────────┘     └────────────────┘
                            │
                            ▼
                 ┌──────────────────────┐
                 │ Background Workers   │
                 │ Async Processing     │
                 └──────────────────────┘
```

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| AI / GenAI | Locally Hosted LLMs (Ollama) |
| Embeddings | Embedding Models |
| AI Capabilities | Classification, Summarization, Sentiment Analysis, Information Extraction |
| Semantic Search | Embeddings-based Retrieval |
| Email Integration | Gmail API |
| Calendar Integration | Google Calendar API |
| Testing | Pytest |
| Development Assistance | GitHub Copilot |
| Frontend | Responsive Web Application |
| Background Processing | Python Background Workers |
| Version Control | Git & GitHub |

---

## ⚡ Performance & Processing Architecture

The application uses background processing to keep the user experience responsive.

- **Fast Email Processing:** Gmail polling performs immediate deterministic analysis.
- **Background AI Enrichment:** Ollama inference, embedding generation, and attachment processing run through background jobs.
- **API-Driven Architecture:** The frontend communicates with the backend through JSON REST APIs instead of rerunning the entire Python application.
- **Modular Execution:** A single command starts the backend, background workers, and user interface.

### Gmail Synchronization

The default local setup uses Gmail polling at 20-second intervals.

True Gmail Push Notifications can be enabled using Google Cloud Pub/Sub and a publicly accessible HTTPS endpoint. Local polling is used by default so the application can run on a regular Windows machine without exposing a local server to the internet.

---

## 🔒 Privacy & Safety

SmartMail Agent is designed with a local-first AI architecture.

- Uses locally hosted LLMs for AI-powered email processing.
- Keeps sensitive actions under user control.
- Requires approval before calendar event creation and other sensitive actions.
- Does not automatically send emails by default.
- Supports local execution without requiring a publicly accessible server.

**Note:** Gmail and Google Calendar integrations still communicate with Google's services. Local LLM inference does not mean that every part of the application operates offline.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Ollama installed and running
- A supported local LLM and embedding model
- Google Cloud project with Gmail API and Google Calendar API enabled
- Google OAuth credentials

### Installation

```bash
# Clone the repository
git clone <YOUR_REPOSITORY_URL>

# Navigate to the project directory
cd <PROJECT_DIRECTORY>

# Create a virtual environment
python -m venv venv

# Activate the environment (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configure Environment Variables

Create a `.env` file in the project root and configure the required credentials and application settings.

```env
# Google API Configuration
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret

# Local LLM Configuration
OLLAMA_BASE_URL=http://localhost:11434
```

Use the actual environment variable names required by your application. Never commit OAuth credentials, API keys, tokens, or other secrets to GitHub.

### Run the Application

Start Ollama and ensure the required models are available.

Then run the application's startup command:

```bash
# Replace with the actual startup command
python main.py
```

Refer to the project configuration and requirements for the exact model and startup settings.

---

## 🧪 Testing

Run the test suite using pytest:

```bash
pytest
```

The tests cover API endpoint behavior and email classification logic.

---

## 🔮 Future Enhancements

- Improve retrieval accuracy using advanced RAG techniques.
- Add support for more email providers.
- Introduce configurable AI models and model selection.
- Improve attachment understanding and multimodal document processing.
- Add advanced email automation with configurable user-defined rules.
- Expand automated testing and API integration coverage.

---

## 👨‍💻 Project Highlights

SmartMail Agent demonstrates the practical application of:

- Local LLM integration and GenAI application development.
- Semantic search and embedding-based information retrieval.
- REST API development using FastAPI.
- Third-party API integration with Gmail and Google Calendar.
- Background processing and asynchronous workflows.
- Email security analysis and human-in-the-loop authorization.
- Unit testing and AI-assisted software development.

**Built with Python, FastAPI, Local LLMs, and a focus on intelligent email automation.**
