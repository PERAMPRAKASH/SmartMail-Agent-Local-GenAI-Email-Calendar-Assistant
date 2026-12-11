from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')

def env_bool(name: str, default: bool=False) -> bool:
    raw = os.getenv(name, 'true' if default else 'false').strip().lower()
    return raw in {'1','true','yes','on'}

def env_int(name: str, default: int, minimum: int=0) -> int:
    try: value = int(os.getenv(name, str(default)))
    except ValueError: value = default
    return max(value, minimum)

def env_csv(name: str, default: str='') -> tuple[str,...]:
    return tuple(x.strip() for x in os.getenv(name, default).split(',') if x.strip())

@dataclass(frozen=True)
class Settings:
    root: Path = ROOT
    data_dir: Path = ROOT / 'data'
    attachment_dir: Path = ROOT / 'data' / 'attachments'
    knowledge_dir: Path = ROOT / 'knowledge'
    credentials_path: Path = ROOT / 'credentials.json'
    token_path: Path = ROOT / 'token.json'
    database_path: Path = ROOT / os.getenv('DATABASE_PATH','data/mailpilot.db')
    host: str = os.getenv('APP_HOST','127.0.0.1')
    port: int = env_int('APP_PORT',8787,1)
    timezone: str = os.getenv('USER_TIMEZONE','Asia/Kolkata')
    gmail_query: str = os.getenv('GMAIL_QUERY','in:inbox newer_than:30d')
    sync_interval: int = env_int('SYNC_INTERVAL_SECONDS',20,10)
    sync_batch: int = env_int('SYNC_BATCH_SIZE',30,1)
    ollama_url: str = os.getenv('OLLAMA_URL','http://127.0.0.1:11434').rstrip('/')
    fast_model: str = os.getenv('OLLAMA_FAST_MODEL','qwen3:1.7b')
    deep_model: str = os.getenv('OLLAMA_DEEP_MODEL','qwen3:4b')
    embed_model: str = os.getenv('OLLAMA_EMBED_MODEL','embeddinggemma')
    fast_timeout: int = env_int('FAST_AI_TIMEOUT_SECONDS',35,10)
    deep_timeout: int = env_int('DEEP_AI_TIMEOUT_SECONDS',120,30)
    ai_context: int = env_int('AI_CONTEXT_SIZE',4096,2048)
    max_body_chars: int = env_int('AI_MAX_BODY_CHARS',5000,1000)
    enable_actions: bool = env_bool('ENABLE_GMAIL_ACTIONS',True)
    allow_send: bool = env_bool('ALLOW_SEND',False)
    auto_label: bool = env_bool('AUTO_LABEL_RULES',True)
    auto_archive: bool = env_bool('AUTO_ARCHIVE_RULES',False)
    auto_forward_drafts: bool = env_bool('AUTO_FORWARD_DRAFTS',False)
    max_attachment_mb: int = env_int('MAX_ATTACHMENT_MB',15,1)
    enable_ocr: bool = env_bool('ENABLE_OCR',False)
    tesseract_cmd: str = os.getenv('TESSERACT_CMD','')
    followup_days: int = env_int('FOLLOWUP_AFTER_DAYS',3,1)
    reminder_lead: int = env_int('REMINDER_LEAD_MINUTES',1440,0)
    target_roles: tuple[str,...] = env_csv('TARGET_ROLES','Java Developer,Full Stack Developer,Data Engineer,AI Engineer')
    target_skills: tuple[str,...] = env_csv('TARGET_SKILLS','Java,Spring Boot,React,Angular,Python,AWS,Azure,GCP,SQL')
    trusted_domains: tuple[str,...] = env_csv('TRUSTED_DOMAINS','google.com,accounts.google.com,github.com,linkedin.com,openai.com,microsoft.com,fnp.com')
    crm_webhook: str = os.getenv('CRM_WEBHOOK_URL','').strip()
    ticket_webhook: str = os.getenv('TICKET_WEBHOOK_URL','').strip()
    hr_webhook: str = os.getenv('HR_WEBHOOK_URL','').strip()
    finance_webhook: str = os.getenv('FINANCE_WEBHOOK_URL','').strip()
    automation_key: str = os.getenv('AUTOMATION_API_KEY','').strip()
    log_level: str = os.getenv('LOG_LEVEL','INFO').upper()

    @property
    def scopes(self) -> tuple[str,...]:
        if self.enable_actions:
            return (
                'https://www.googleapis.com/auth/gmail.modify',
                'https://www.googleapis.com/auth/gmail.compose',
                'https://www.googleapis.com/auth/calendar.events',
                'https://www.googleapis.com/auth/calendar.freebusy',
            )
        return ('https://www.googleapis.com/auth/gmail.readonly',)

settings = Settings()
for path in (settings.data_dir, settings.attachment_dir, settings.knowledge_dir):
    path.mkdir(parents=True, exist_ok=True)
