from __future__ import annotations

import json, sqlite3, uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

NOW = lambda: datetime.now(timezone.utc).isoformat()

def jd(value: Any) -> str:
    return json.dumps(value if value is not None else {}, ensure_ascii=False)

def jl(value: str | None, default):
    try: return json.loads(value or '')
    except (json.JSONDecodeError, TypeError): return default

SCHEMA = r"""
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS emails(
 id TEXT PRIMARY KEY, thread_id TEXT NOT NULL DEFAULT '', message_id TEXT NOT NULL DEFAULT '', sender_name TEXT NOT NULL DEFAULT '', sender_email TEXT NOT NULL DEFAULT '',
 recipients_json TEXT NOT NULL DEFAULT '[]', subject TEXT NOT NULL DEFAULT '', received_at TEXT NOT NULL DEFAULT '', snippet TEXT NOT NULL DEFAULT '',
 body TEXT NOT NULL DEFAULT '', labels_json TEXT NOT NULL DEFAULT '[]', category TEXT NOT NULL DEFAULT 'other', priority TEXT NOT NULL DEFAULT 'medium',
 urgency_score INTEGER NOT NULL DEFAULT 30, decision_lane TEXT NOT NULL DEFAULT 'read_later', purpose TEXT NOT NULL DEFAULT '', summary TEXT NOT NULL DEFAULT '',
 request_text TEXT NOT NULL DEFAULT '', recommended_action TEXT NOT NULL DEFAULT '', due_at TEXT NOT NULL DEFAULT '', sentiment TEXT NOT NULL DEFAULT 'neutral',
 language TEXT NOT NULL DEFAULT 'English', security_json TEXT NOT NULL DEFAULT '{}', attachments_json TEXT NOT NULL DEFAULT '[]',
 reply_options_json TEXT NOT NULL DEFAULT '[]', draft_reply TEXT NOT NULL DEFAULT '', meeting_json TEXT NOT NULL DEFAULT '{}', job_json TEXT NOT NULL DEFAULT '{}',
 finance_json TEXT NOT NULL DEFAULT '{}', action_items_json TEXT NOT NULL DEFAULT '[]', workflow_state TEXT NOT NULL DEFAULT 'new',
 ai_status TEXT NOT NULL DEFAULT 'instant', indexed INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_emails_received ON emails(received_at DESC);
CREATE INDEX IF NOT EXISTS idx_emails_lane ON emails(decision_lane, urgency_score DESC);
CREATE TABLE IF NOT EXISTS tasks(
 id INTEGER PRIMARY KEY AUTOINCREMENT, email_id TEXT, title TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', due_at TEXT NOT NULL DEFAULT '',
 reminder_at TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY, kind TEXT NOT NULL, email_id TEXT, payload_json TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'pending',
 result_json TEXT NOT NULL DEFAULT '{}', error TEXT NOT NULL DEFAULT '', attempts INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status, created_at);
CREATE TABLE IF NOT EXISTS rules(
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, sender_pattern TEXT NOT NULL DEFAULT '', subject_pattern TEXT NOT NULL DEFAULT '',
 category TEXT NOT NULL DEFAULT '', priority_boost INTEGER NOT NULL DEFAULT 0, auto_label TEXT NOT NULL DEFAULT '', auto_archive INTEGER NOT NULL DEFAULT 0,
 forward_to TEXT NOT NULL DEFAULT '', create_task INTEGER NOT NULL DEFAULT 0, webhook_url TEXT NOT NULL DEFAULT '', enabled INTEGER NOT NULL DEFAULT 1,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS followups(
 id INTEGER PRIMARY KEY AUTOINCREMENT, thread_id TEXT NOT NULL UNIQUE, sent_message_id TEXT NOT NULL, recipient TEXT NOT NULL DEFAULT '',
 subject TEXT NOT NULL DEFAULT '', sent_at TEXT NOT NULL DEFAULT '', due_at TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'waiting',
 draft_text TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS embeddings(
 id INTEGER PRIMARY KEY AUTOINCREMENT, source_type TEXT NOT NULL, source_id TEXT NOT NULL, chunk_index INTEGER NOT NULL DEFAULT 0,
 chunk_text TEXT NOT NULL, vector_json TEXT NOT NULL, created_at TEXT NOT NULL,
 UNIQUE(source_type, source_id, chunk_index)
);
CREATE TABLE IF NOT EXISTS activity(
 id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, email_id TEXT, details_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS app_state(key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL);
"""

JSON_FIELDS = {'recipients_json':[], 'labels_json':[], 'security_json':{}, 'attachments_json':[], 'reply_options_json':[], 'meeting_json':{}, 'job_json':{}, 'finance_json':{}, 'action_items_json':[]}

class Database:
    def __init__(self, path: Path):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True); self.init()
    def connect(self):
        c=sqlite3.connect(self.path,timeout=30); c.row_factory=sqlite3.Row; c.execute('PRAGMA busy_timeout=30000'); return c
    def init(self):
        with closing(self.connect()) as c:
            c.executescript(SCHEMA)
            try: c.execute("SELECT message_id FROM emails LIMIT 1")
            except sqlite3.OperationalError: c.execute("ALTER TABLE emails ADD COLUMN message_id TEXT NOT NULL DEFAULT ''")
            c.commit()
    def decode(self,row):
        if not row:return None
        d=dict(row)
        for k,default in JSON_FIELDS.items():
            if k in d:d[k]=jl(d[k],default)
        for k in ('auto_archive','create_task','enabled','indexed'):
            if k in d:d[k]=bool(d[k])
        return d
    def has_email(self,email_id):
        with closing(self.connect()) as c:return c.execute('SELECT 1 FROM emails WHERE id=?',(email_id,)).fetchone() is not None
    def upsert_email(self,email:dict,analysis:dict):
        now=NOW(); fields={
          'id':email['id'],'thread_id':email.get('thread_id',''),'message_id':email.get('message_id',''),'sender_name':email.get('sender_name',''),'sender_email':email.get('sender_email',''),
          'recipients_json':jd(email.get('recipients',[])),'subject':email.get('subject',''),'received_at':email.get('received_at',''),'snippet':email.get('snippet',''),
          'body':email.get('body',''),'labels_json':jd(email.get('labels',[])),'category':analysis.get('category','other'),'priority':analysis.get('priority','medium'),
          'urgency_score':int(analysis.get('urgency_score',30)),'decision_lane':analysis.get('decision_lane','read_later'),'purpose':analysis.get('purpose',''),
          'summary':analysis.get('summary',email.get('snippet','')),'request_text':analysis.get('request_text',''),'recommended_action':analysis.get('recommended_action',''),
          'due_at':analysis.get('due_at',''),'sentiment':analysis.get('sentiment','neutral'),'language':analysis.get('language','English'),
          'security_json':jd(analysis.get('security',{})),'attachments_json':jd(email.get('attachments',analysis.get('attachments',[]))),
          'reply_options_json':jd(analysis.get('reply_options',[])),'draft_reply':analysis.get('draft_reply',''),'meeting_json':jd(analysis.get('meeting',{})),
          'job_json':jd(analysis.get('job',{})),'finance_json':jd(analysis.get('finance',{})),'action_items_json':jd(analysis.get('action_items',[])),
          'workflow_state':analysis.get('workflow_state','new'),'ai_status':analysis.get('ai_status','instant'),'indexed':int(bool(analysis.get('indexed',False))),
          'created_at':now,'updated_at':now}
        cols=list(fields); vals=[fields[k] for k in cols]; updates=','.join(f'{k}=excluded.{k}' for k in cols if k not in {'id','created_at'})
        with closing(self.connect()) as c:
            c.execute(f"INSERT INTO emails({','.join(cols)}) VALUES({','.join('?' for _ in cols)}) ON CONFLICT(id) DO UPDATE SET {updates}",vals); c.commit()
    def update_email(self,email_id:str,**changes):
        if not changes:return
        for k in list(changes):
            if k in JSON_FIELDS: changes[k]=jd(changes[k])
        changes['updated_at']=NOW(); sql=','.join(f'{k}=?' for k in changes)
        with closing(self.connect()) as c:c.execute(f'UPDATE emails SET {sql} WHERE id=?',(*changes.values(),email_id));c.commit()
    def get_email(self,email_id):
        with closing(self.connect()) as c:return self.decode(c.execute('SELECT * FROM emails WHERE id=?',(email_id,)).fetchone())
    def list_emails(self,limit=100,lane='',category='',state='',q=''):
        wh=[]; p=[]
        if lane:wh.append('decision_lane=?');p.append(lane)
        if category:wh.append('category=?');p.append(category)
        if state:wh.append('workflow_state=?');p.append(state)
        if q:
            wh.append('(subject LIKE ? OR sender_email LIKE ? OR sender_name LIKE ? OR summary LIKE ? OR body LIKE ?)'); s=f'%{q}%';p.extend([s]*5)
        sql='SELECT * FROM emails'+((' WHERE '+' AND '.join(wh)) if wh else '')+' ORDER BY urgency_score DESC, received_at DESC LIMIT ?';p.append(limit)
        with closing(self.connect()) as c:return [self.decode(x) for x in c.execute(sql,p).fetchall()]
    def dashboard(self):
        with closing(self.connect()) as c:
            counts={r['decision_lane']:r['n'] for r in c.execute("SELECT decision_lane,COUNT(*) n FROM emails WHERE workflow_state NOT IN ('done','ignored') GROUP BY decision_lane")}
            totals=c.execute("SELECT COUNT(*) total,SUM(CASE WHEN workflow_state NOT IN ('done','ignored') THEN 1 ELSE 0 END) active,SUM(CASE WHEN ai_status='enriched' THEN 1 ELSE 0 END) enriched FROM emails").fetchone()
            tasks=c.execute("SELECT COUNT(*) FROM tasks WHERE status='open'").fetchone()[0]
            waiting=c.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('pending','running','retry')").fetchone()[0]
            return {'counts':counts,'total':totals['total'] or 0,'active':totals['active'] or 0,'enriched':totals['enriched'] or 0,'open_tasks':tasks,'jobs_waiting':waiting}
    def enqueue(self,kind,email_id=None,payload=None):
        jid=str(uuid.uuid4());now=NOW()
        with closing(self.connect()) as c:c.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?)',(jid,kind,email_id,jd(payload or {}),'pending','{}','',0,now,now));c.commit()
        return jid
    def claim_job(self):
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE'); row=c.execute("SELECT * FROM jobs WHERE status IN ('pending','retry') ORDER BY created_at LIMIT 1").fetchone()
            if not row:c.commit();return None
            c.execute("UPDATE jobs SET status='running',attempts=attempts+1,updated_at=? WHERE id=?",(NOW(),row['id']));c.commit();return self.decode_job(row)
    def decode_job(self,row):
        if not row:return None
        d=dict(row);d['payload']=jl(d.pop('payload_json'),{});d['result']=jl(d.pop('result_json'),{});return d
    def finish_job(self,jid,result):
        with closing(self.connect()) as c:c.execute("UPDATE jobs SET status='completed',result_json=?,error='',updated_at=? WHERE id=?",(jd(result),NOW(),jid));c.commit()
    def fail_job(self,jid,error,retry=False):
        status='retry' if retry else 'failed'
        with closing(self.connect()) as c:c.execute('UPDATE jobs SET status=?,error=?,updated_at=? WHERE id=?',(status,str(error)[:2000],NOW(),jid));c.commit()
    def get_job(self,jid):
        with closing(self.connect()) as c:return self.decode_job(c.execute('SELECT * FROM jobs WHERE id=?',(jid,)).fetchone())
    def add_task(self,email_id,title,details='',due_at='',reminder_at=''):
        now=NOW()
        with closing(self.connect()) as c:
            c.execute('INSERT INTO tasks(email_id,title,details,due_at,reminder_at,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',(email_id,title,details,due_at,reminder_at,'open',now,now));c.commit()
    def tasks(self,status='open'):
        with closing(self.connect()) as c:return [dict(x) for x in c.execute('SELECT * FROM tasks WHERE status=? ORDER BY due_at="",due_at,created_at DESC',(status,)).fetchall()]
    def task_status(self,task_id,status):
        with closing(self.connect()) as c:c.execute('UPDATE tasks SET status=?,updated_at=? WHERE id=?',(status,NOW(),task_id));c.commit()
    def rules(self):
        with closing(self.connect()) as c:return [self.decode(x) for x in c.execute('SELECT * FROM rules ORDER BY enabled DESC,name').fetchall()]
    def add_rule(self,data):
        if not (data.get('sender_pattern') or data.get('subject_pattern')):raise ValueError('Enter a sender or subject pattern')
        now=NOW()
        with closing(self.connect()) as c:
            c.execute('INSERT INTO rules(name,sender_pattern,subject_pattern,category,priority_boost,auto_label,auto_archive,forward_to,create_task,webhook_url,enabled,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(
                data.get('name') or 'Automation rule',data.get('sender_pattern',''),data.get('subject_pattern',''),data.get('category',''),int(data.get('priority_boost',0)),data.get('auto_label',''),int(bool(data.get('auto_archive'))),data.get('forward_to',''),int(bool(data.get('create_task'))),data.get('webhook_url',''),1,now,now));c.commit()
    def delete_rule(self,rid):
        with closing(self.connect()) as c:c.execute('DELETE FROM rules WHERE id=?',(rid,));c.commit()
    def add_embedding(self,stype,sid,idx,text,vector):
        with closing(self.connect()) as c:c.execute('INSERT OR REPLACE INTO embeddings(source_type,source_id,chunk_index,chunk_text,vector_json,created_at) VALUES(?,?,?,?,?,?)',(stype,sid,idx,text,jd(vector),NOW()));c.commit()
    def embeddings(self,stype='email'):
        with closing(self.connect()) as c:return [dict(x) for x in c.execute('SELECT * FROM embeddings WHERE source_type=?',(stype,)).fetchall()]
    def log(self,event,email_id=None,details=None):
        with closing(self.connect()) as c:c.execute('INSERT INTO activity(event_type,email_id,details_json,created_at) VALUES(?,?,?,?)',(event,email_id,jd(details or {}),NOW()));c.commit()
    def activity(self,limit=30):
        with closing(self.connect()) as c:return [dict(x) for x in c.execute('SELECT * FROM activity ORDER BY id DESC LIMIT ?',(limit,)).fetchall()]
    def set_state(self,key,value):
        with closing(self.connect()) as c:c.execute('INSERT INTO app_state VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at',(key,str(value),NOW()));c.commit()
    def get_state(self,key,default=''):
        with closing(self.connect()) as c:
            r=c.execute('SELECT value FROM app_state WHERE key=?',(key,)).fetchone();return r[0] if r else default
