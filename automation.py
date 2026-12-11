from __future__ import annotations
import fnmatch,re,requests

class Automation:
    def __init__(self,db,gmail,settings):self.db=db;self.gmail=gmail;self.settings=settings
    def matching(self,email):
        out=[];sender=email.get('sender_email','').lower();subject=email.get('subject','').lower()
        for r in self.db.rules():
            if not r['enabled']:continue
            sp=r.get('sender_pattern','').lower();sub=r.get('subject_pattern','').lower()
            sm=not sp or fnmatch.fnmatch(sender,sp) or sp in sender
            qm=not sub or sub in subject
            if sm and qm:out.append(r)
        return out
    def apply(self,email,analysis):
        for r in self.matching(email):
            if r.get('category'):analysis['category']=r['category']
            analysis['urgency_score']=min(100,int(analysis.get('urgency_score',30))+int(r.get('priority_boost',0)))
            if r.get('create_task'):self.db.add_task(email['id'],'Review: '+email.get('subject',''),analysis.get('summary',''),analysis.get('due_at',''))
            if self.settings.enable_actions and self.settings.auto_label and r.get('auto_label'):
                try:self.gmail.label(email['id'],r['auto_label'])
                except Exception as e:self.db.log('rule_label_error',email['id'],{'error':str(e)})
            if self.settings.enable_actions and self.settings.auto_archive and r.get('auto_archive'):
                try:self.gmail.archive(email['id'])
                except Exception as e:self.db.log('rule_archive_error',email['id'],{'error':str(e)})
            if self.settings.enable_actions and self.settings.auto_forward_drafts and r.get('forward_to'):
                try:self.gmail.forward_draft(email,r['forward_to'],'Forwarded automatically by your MailPilot rule for review.')
                except Exception as e:self.db.log('rule_forward_error',email['id'],{'error':str(e)})
            if r.get('webhook_url'):
                try:requests.post(r['webhook_url'],json={'email':email,'analysis':analysis},headers={'Authorization':'Bearer '+self.settings.automation_key} if self.settings.automation_key else {},timeout=10).raise_for_status()
                except Exception as e:self.db.log('rule_webhook_error',email['id'],{'error':str(e)})
        return analysis
