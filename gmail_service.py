from __future__ import annotations
import base64,html,re
from datetime import datetime,timezone
from email.header import decode_header,make_header
from email.message import EmailMessage
from email.utils import parseaddr
from bs4 import BeautifulSoup
from googleapiclient.discovery import build

URL_RE=re.compile(r'https?://[^\s<>"\']+',re.I)
def decode(v):
    try:return str(make_header(decode_header(v or '')))
    except:return v or ''
def b64(data):
    if not data:return ''
    return base64.urlsafe_b64decode(data+'='*(-len(data)%4)).decode('utf-8','replace')
def header(headers,name):
    vals=[decode(x.get('value','')) for x in headers if x.get('name','').lower()==name.lower()];return vals[0] if vals else ''
def headers_all(headers,name):return ' '.join(decode(x.get('value','')) for x in headers if x.get('name','').lower()==name.lower())

class Gmail:
    def __init__(self,auth):self.auth=auth
    def service(self):return build('gmail','v1',credentials=self.auth.credentials(False),cache_discovery=False)
    def account(self):return self.service().users().getProfile(userId='me').execute().get('emailAddress','')
    def list_ids(self,query,limit):
        r=self.service().users().messages().list(userId='me',q=query,maxResults=limit).execute();return [x['id'] for x in r.get('messages',[])]
    def get_message(self,mid):
        svc=self.service();m=svc.users().messages().get(userId='me',id=mid,format='full').execute();p=m.get('payload',{});hs=p.get('headers',[])
        sender=header(hs,'From');sn,se=parseaddr(sender);body,urls=self._body(svc,mid,p);atts=[];stack=[p]
        while stack:
            part=stack.pop();stack.extend(part.get('parts',[]) or []);fn=part.get('filename','')
            if fn:atts.append({'filename':decode(fn),'mime_type':part.get('mimeType','application/octet-stream'),'size':int(part.get('body',{}).get('size',0) or 0),'attachment_id':part.get('body',{}).get('attachmentId','')})
        ts=datetime.fromtimestamp(int(m.get('internalDate','0'))/1000,tz=timezone.utc).isoformat()
        return {'id':mid,'thread_id':m.get('threadId',''),'message_id':header(hs,'Message-ID'),'sender_name':sn or se or 'Unknown','sender_email':se or sender,'recipients':[header(hs,'To')],'subject':header(hs,'Subject') or '(no subject)','received_at':ts,'snippet':m.get('snippet',''),'body':body,'urls':urls,'attachments':atts,'labels':m.get('labelIds',[]),'authentication_results':headers_all(hs,'Authentication-Results'),'arc_authentication_results':headers_all(hs,'ARC-Authentication-Results'),'received_spf':headers_all(hs,'Received-SPF')}
    def _body(self,svc,mid,payload):
        plain=[];htmls=[];urls=set()
        def walk(part):
            for child in part.get('parts',[]) or []:walk(child)
            if part.get('filename'):return
            mt=part.get('mimeType','');data=part.get('body',{}).get('data','')
            if not data:return
            raw=b64(data);urls.update(URL_RE.findall(raw))
            if mt=='text/plain':plain.append(raw)
            elif mt=='text/html':
                soup=BeautifulSoup(raw,'html.parser');htmls.append(soup.get_text('\n',strip=True));urls.update(a.get('href') for a in soup.find_all('a',href=True) if str(a.get('href')).startswith('http'))
        walk(payload)
        text='\n\n'.join(plain or htmls)
        if not text and payload.get('body',{}).get('data'):text=b64(payload['body']['data'])
        return html.unescape(text).strip(),sorted(x for x in urls if x)
    def thread(self,tid):
        t=self.service().users().threads().get(userId='me',id=tid,format='full').execute();return [self.get_message(x['id']) for x in t.get('messages',[])]
    def attachment(self,mid,aid):return base64.urlsafe_b64decode(self.service().users().messages().attachments().get(userId='me',messageId=mid,id=aid).execute()['data']+'==')
    def mark_read(self,mid):return self.service().users().messages().modify(userId='me',id=mid,body={'removeLabelIds':['UNREAD']}).execute()
    def archive(self,mid):return self.service().users().messages().modify(userId='me',id=mid,body={'removeLabelIds':['INBOX']}).execute()
    def label(self,mid,name):
        svc=self.service();labels=svc.users().labels().list(userId='me').execute().get('labels',[]);found=next((x['id'] for x in labels if x['name']==name),None)
        if not found:found=svc.users().labels().create(userId='me',body={'name':name,'labelListVisibility':'labelShow','messageListVisibility':'show'}).execute()['id']
        return svc.users().messages().modify(userId='me',id=mid,body={'addLabelIds':[found]}).execute()
    def reply_draft(self,email,body):
        msg=EmailMessage();msg['To']=email['sender_email'];msg['Subject']=email['subject'] if email['subject'].lower().startswith('re:') else 'Re: '+email['subject']
        ref=email.get('message_id') or email['id']
        msg['In-Reply-To']=ref;msg['References']=ref;msg.set_content(body)
        raw=base64.urlsafe_b64encode(msg.as_bytes()).decode();return self.service().users().drafts().create(userId='me',body={'message':{'raw':raw,'threadId':email['thread_id']}}).execute()
    def forward_draft(self,email,to,body=''):
        msg=EmailMessage();msg['To']=to;msg['Subject']='Fwd: '+email['subject'];msg.set_content((body+'\n\n---------- Forwarded message ----------\nFrom: '+email['sender_email']+'\nSubject: '+email['subject']+'\n\n'+email['body']).strip());raw=base64.urlsafe_b64encode(msg.as_bytes()).decode();return self.service().users().drafts().create(userId='me',body={'message':{'raw':raw}}).execute()
    def send_draft(self,did):return self.service().users().drafts().send(userId='me',body={'id':did}).execute()
    def sent_candidates(self,days,limit=50):
        return self.list_ids(f'in:sent older_than:{days}d newer_than:30d',limit)
