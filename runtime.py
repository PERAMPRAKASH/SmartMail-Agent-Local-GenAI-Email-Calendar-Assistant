from __future__ import annotations
import logging,threading,time,traceback
from datetime import datetime,timedelta,timezone

from attachments import AttachmentExtractor
from automation import Automation
from calendar_service import Calendar
from config import settings
from db import Database
from gmail_service import Gmail
from google_auth import GoogleAuth
from intelligence import instant,deep_schema,deep_prompt,merge
from ollama_service import Ollama
from security import assess
from semantic import Semantic

log=logging.getLogger('mailpilot')

class Runtime:
    def __init__(self):
        self.db=Database(settings.database_path);self.auth=GoogleAuth(settings.credentials_path,settings.token_path,settings.scopes);self.gmail=Gmail(self.auth);self.calendar=Calendar(self.auth,settings.timezone)
        self.ollama=Ollama(settings.ollama_url,settings.fast_model,settings.deep_model,settings.embed_model,settings.fast_timeout,settings.deep_timeout,settings.ai_context)
        self.attachments=AttachmentExtractor(settings.attachment_dir,settings.max_attachment_mb,settings.enable_ocr,settings.tesseract_cmd);self.semantic=Semantic(self.db,self.ollama);self.automation=Automation(self.db,self.gmail,settings)
        self.stop=threading.Event();self.threads=[];self.sync_lock=threading.Lock()
    def start(self):
        for name,target in [('mail-sync',self.poll_loop),('ai-worker-1',self.worker_loop),('ai-worker-2',self.worker_loop),('scheduler',self.scheduler_loop)]:
            t=threading.Thread(name=name,target=target,daemon=True);t.start();self.threads.append(t)
    def shutdown(self):self.stop.set()
    def poll_loop(self):
        time.sleep(2)
        while not self.stop.is_set():
            try:self.sync_once()
            except Exception as e:self.db.set_state('last_sync_error',str(e));log.warning('Sync skipped: %s',e)
            self.stop.wait(settings.sync_interval)
    def sync_once(self):
        if not self.auth.authorized():raise RuntimeError('Google not authorized; run FIRST_RUN.bat')
        if not self.sync_lock.acquire(blocking=False):return {'status':'already_running'}
        try:
            ids=self.gmail.list_ids(settings.gmail_query,settings.sync_batch);new=0
            for mid in reversed(ids):
                if self.db.has_email(mid):continue
                email=self.gmail.get_message(mid);sec=assess(email,settings.trusted_domains);analysis=instant(email,sec,settings.target_roles,settings.target_skills);analysis=self.automation.apply(email,analysis);self.db.upsert_email(email,analysis)
                self.db.enqueue('enrich',mid);self.db.enqueue('embed',mid)
                if email.get('attachments'):self.db.enqueue('attachments',mid)
                for item in analysis.get('action_items',[]):self.db.add_task(mid,item.get('title','Email task'),analysis.get('summary',''),item.get('due_at',''))
                self.db.log('email_ingested',mid,{'lane':analysis['decision_lane']});new+=1
            self.db.set_state('last_sync_at',datetime.now(timezone.utc).isoformat());self.db.set_state('last_sync_new',new);return {'new':new,'checked':len(ids)}
        finally:self.sync_lock.release()
    def worker_loop(self):
        while not self.stop.is_set():
            job=self.db.claim_job()
            if not job:self.stop.wait(.75);continue
            try:self.db.finish_job(job['id'],self.process_job(job))
            except Exception as e:
                retry=job.get('attempts',0)<2;self.db.fail_job(job['id'],e,retry);log.warning('Job %s failed: %s',job['kind'],e)
    def process_job(self,job):
        email=self.db.get_email(job.get('email_id')) if job.get('email_id') else None;kind=job['kind'];payload=job.get('payload',{})
        if kind=='enrich':
            data=self.ollama.chat_json(deep_prompt(email),deep_schema(),deep=False);merged=merge(email,data);self.db.update_email(email['id'],category=merged['category'],priority=merged['priority'],urgency_score=merged['urgency_score'],decision_lane=merged['decision_lane'],purpose=merged.get('purpose',''),summary=merged.get('summary',''),request_text=merged.get('request_text',''),recommended_action=merged.get('recommended_action',''),due_at=merged.get('due_at',''),sentiment=merged.get('sentiment','neutral'),language=merged.get('language','English'),action_items_json=merged.get('action_items',[]),meeting_json=merged.get('meeting',{}),job_json=merged.get('job',{}),finance_json=merged.get('finance',{}),ai_status='enriched')
            return {'status':'enriched'}
        if kind=='embed':return {'chunks':self.semantic.index_email(email)}
        if kind=='attachments':
            results=[]
            for a in email.get('attachments_json',[]):
                if a.get('attachment_id'):
                    data=self.gmail.attachment(email['id'],a['attachment_id']);results.append(self.attachments.save_extract(email['id'],a['filename'],a.get('mime_type',''),data))
            self.db.update_email(email['id'],attachments_json=results);return {'attachments':results}
        if kind=='reply':
            prompt=f"Write three concise professional reply choices and one complete draft. Email: {email['subject']}\n{email['body'][:6000]}"
            schema={'type':'object','properties':{'options':{'type':'array','items':{'type':'string'}},'draft':{'type':'string'}},'required':['options','draft'],'additionalProperties':False};r=self.ollama.chat_json(prompt,schema,deep=True);self.db.update_email(email['id'],reply_options_json=r['options'],draft_reply=r['draft']);return r
        if kind=='translate':
            lang=payload.get('language','English')
            system=f"You are a professional translator. Translate the text into {lang} accurately. Preserve names, dates, numbers, and layout formatting. Return ONLY the translation, with no introductory or concluding remarks."
            prompt=f"Translate this email into {lang}:\n\n{email['body'][:9000]}"
            return {'text':self.ollama.chat_text(prompt,deep=True,system=system).strip()}
        if kind=='thread_summary':
            msgs=self.gmail.thread(email['thread_id']);text='\n\n'.join(f"{m['sender_email']}: {m['body'][:3000]}" for m in msgs)
            system="You are an AI email assistant. Summarize this conversation thread clearly, listing decisions, unresolved questions, task owners, and deadlines."
            prompt=f"Email thread conversation:\n\n{text}"
            return {'text':self.ollama.chat_text(prompt,deep=True,system=system).strip()}
        if kind=='ask':
            results=self.semantic.search(payload.get('question',''),8);context='\n\n'.join(f"ID {x['email']['id']} | {x['email']['subject']} | {x['email']['summary']}" for x in results)
            system="You are a helpful AI assistant. Answer the user's question using ONLY the provided mailbox records. Reference the email subjects in your answer."
            prompt=f"Question: {payload.get('question','')}\n\nMailbox Records:\n{context}"
            return {'text':self.ollama.chat_text(prompt,deep=True,system=system).strip(),'matches':[x['email']['id'] for x in results]}
        if kind=='reanalyze':self.db.enqueue('enrich',email['id']);self.db.enqueue('embed',email['id']);return {'queued':True}
        raise ValueError('Unknown job kind: '+kind)
    def scheduler_loop(self):
        while not self.stop.is_set():
            try:
                now=datetime.now(timezone.utc);last=self.db.get_state('last_followup_scan','')
                if not last or (now-datetime.fromisoformat(last)).total_seconds()>21600:self.scan_followups();self.db.set_state('last_followup_scan',now.isoformat())
            except Exception as e:log.debug('Scheduler: %s',e)
            self.stop.wait(60)
    def scan_followups(self):
        if not self.auth.authorized():return 0
        count=0
        for mid in self.gmail.sent_candidates(settings.followup_days,30):
            try:
                msg=self.gmail.get_message(mid);thread=self.gmail.thread(msg['thread_id']);sent_time=datetime.fromisoformat(msg['received_at']);replied=any(m['sender_email']!=self.gmail.account() and datetime.fromisoformat(m['received_at'])>sent_time for m in thread)
                if not replied:
                    due=(sent_time+timedelta(days=settings.followup_days)).isoformat();self.db.log('followup_due',mid,{'thread_id':msg['thread_id'],'subject':msg['subject'],'due_at':due});count+=1
            except:continue
        return count
    def status(self):
        return {'google_authorized':self.auth.authorized(),'last_sync_at':self.db.get_state('last_sync_at','Never'),'last_sync_error':self.db.get_state('last_sync_error',''),'last_sync_new':self.db.get_state('last_sync_new','0'),'models':{'fast':settings.fast_model,'deep':settings.deep_model,'embed':settings.embed_model},'poll_seconds':settings.sync_interval}
