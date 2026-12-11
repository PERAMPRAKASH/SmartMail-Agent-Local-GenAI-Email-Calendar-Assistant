from __future__ import annotations
import logging
from contextlib import asynccontextmanager
from datetime import datetime,timedelta,timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field

from config import settings
from runtime import Runtime

logging.basicConfig(level=getattr(logging,settings.log_level,logging.INFO),format='%(asctime)s | %(levelname)s | %(name)s | %(message)s')
runtime=Runtime()

@asynccontextmanager
async def lifespan(app):
    runtime.start();yield;runtime.shutdown()
app=FastAPI(title='MailPilot Pro',version='6.0',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=settings.root/'static'),name='static')

class JobReq(BaseModel): language:str='English'; question:str=''
class StateReq(BaseModel): state:str
class GmailReq(BaseModel): body:str=''; label:str=''; to:str=''; draft_id:str=''
class RuleReq(BaseModel):
    name:str='';sender_pattern:str='';subject_pattern:str='';category:str='';priority_boost:int=0;auto_label:str='';auto_archive:bool=False;forward_to:str='';create_task:bool=False;webhook_url:str=''
class TaskReq(BaseModel): title:str;details:str='';due_at:str='';email_id:str|None=None
class EventReq(BaseModel):title:str;start:str;end:str;location:str='';description:str='';attendees:list[str]=Field(default_factory=list)
class AvailabilityReq(BaseModel):start:str;end:str;duration:int=30

@app.get('/')
def index():return FileResponse(settings.root/'static'/'index.html')
@app.get('/api/health')
def health():
    result={'ok':True,'runtime':runtime.status(),'dashboard':runtime.db.dashboard()}
    try:result['ollama_version']=runtime.ollama.version().get('version');result['models_ok']={x:runtime.ollama.model_exists(x) for x in (settings.fast_model,settings.deep_model,settings.embed_model)}
    except Exception as e:result['ok']=False;result['ollama_error']=str(e)
    return result
@app.get('/api/dashboard')
def dashboard():return {'stats':runtime.db.dashboard(),'focus':runtime.db.list_emails(8,state='new'),'activity':runtime.db.activity(12),'runtime':runtime.status()}
@app.get('/api/emails')
def emails(limit:int=100,lane:str='',category:str='',state:str='',q:str=''):return runtime.db.list_emails(limit,lane,category,state,q)
@app.get('/api/emails/{email_id}')
def email(email_id:str):
    value=runtime.db.get_email(email_id)
    if not value:raise HTTPException(404,'Email not found')
    return value
@app.post('/api/sync')
def sync():
    try:return runtime.sync_once()
    except Exception as e:raise HTTPException(400,str(e))
@app.post('/api/emails/{email_id}/jobs/{kind}')
def email_job(email_id:str,kind:str,body:JobReq):
    if not runtime.db.get_email(email_id):raise HTTPException(404,'Email not found')
    allowed={'reply','translate','thread_summary','reanalyze','attachments','embed'}
    if kind not in allowed:raise HTTPException(400,'Unsupported operation')
    return {'job_id':runtime.db.enqueue(kind,email_id,body.model_dump())}
@app.post('/api/ask')
def ask(body:JobReq):
    if not body.question.strip():raise HTTPException(400,'Question is required')
    return {'job_id':runtime.db.enqueue('ask',None,body.model_dump())}
@app.get('/api/jobs/{job_id}')
def job(job_id:str):
    value=runtime.db.get_job(job_id)
    if not value:raise HTTPException(404,'Job not found')
    return value
@app.post('/api/emails/{email_id}/workflow')
def workflow(email_id:str,body:StateReq):
    if body.state not in {'new','in_progress','done','snoozed','ignored'}:raise HTTPException(400,'Invalid state')
    runtime.db.update_email(email_id,workflow_state=body.state);runtime.db.log('workflow_'+body.state,email_id);return {'ok':True}
@app.post('/api/emails/{email_id}/gmail/{action}')
def gmail_action(email_id:str,action:str,body:GmailReq):
    email=runtime.db.get_email(email_id)
    if not email:raise HTTPException(404,'Email not found')
    if not settings.enable_actions:raise HTTPException(403,'Gmail actions are disabled in .env')
    try:
        if action=='mark-read':result=runtime.gmail.mark_read(email_id)
        elif action=='archive':result=runtime.gmail.archive(email_id)
        elif action=='label':
            if not body.label.strip():raise HTTPException(400,'Label is required')
            result=runtime.gmail.label(email_id,body.label.strip())
        elif action=='create-draft':
            if not body.body.strip():raise HTTPException(400,'Draft body is required')
            result=runtime.gmail.reply_draft(email,body.body)
        elif action=='forward-draft':
            if not body.to.strip():raise HTTPException(400,'Forward address is required')
            result=runtime.gmail.forward_draft(email,body.to,body.body)
        elif action=='send-draft':
            if not settings.allow_send:raise HTTPException(403,'Sending is disabled. Set ALLOW_SEND=true only after review.')
            result=runtime.gmail.send_draft(body.draft_id)
        else:raise HTTPException(400,'Unsupported Gmail action')
        runtime.db.log('gmail_'+action,email_id,result);return result
    except HTTPException:raise
    except Exception as e:raise HTTPException(400,str(e))
@app.get('/api/tasks')
def tasks(status:str='open'):return runtime.db.tasks(status)
@app.post('/api/tasks')
def add_task(body:TaskReq):runtime.db.add_task(body.email_id,body.title,body.details,body.due_at);return {'ok':True}
@app.post('/api/tasks/{task_id}/{status}')
def task_status(task_id:int,status:str):runtime.db.task_status(task_id,status);return {'ok':True}
@app.get('/api/rules')
def rules():return runtime.db.rules()
@app.post('/api/rules')
def add_rule(body:RuleReq):
    try:runtime.db.add_rule(body.model_dump());return {'ok':True}
    except ValueError as e:raise HTTPException(400,str(e))
@app.delete('/api/rules/{rule_id}')
def delete_rule(rule_id:int):runtime.db.delete_rule(rule_id);return {'ok':True}
@app.get('/api/search')
def search(q:str,limit:int=10):
    if not q.strip():return []
    try:return runtime.semantic.search(q,limit)
    except Exception:return [{'score':0,'email':x} for x in runtime.db.list_emails(limit,q=q)]
@app.post('/api/calendar/availability')
def availability(body:AvailabilityReq):
    try:return runtime.calendar.free_slots(body.start,body.end,body.duration)
    except Exception as e:raise HTTPException(400,str(e))
@app.post('/api/calendar/events')
def event(body:EventReq):
    try:return runtime.calendar.create_event(body.title,body.start,body.end,body.location,body.description,body.attendees)
    except Exception as e:raise HTTPException(400,str(e))
@app.get('/api/followups')
def followups():return [x for x in runtime.db.activity(100) if x['event_type']=='followup_due']
