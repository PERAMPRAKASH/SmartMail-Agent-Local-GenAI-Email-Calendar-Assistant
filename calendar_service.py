from __future__ import annotations
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from googleapiclient.discovery import build

class Calendar:
    def __init__(self,auth,timezone):self.auth=auth;self.timezone=timezone
    def service(self):return build('calendar','v3',credentials=self.auth.credentials(False),cache_discovery=False)
    def free_slots(self,start,end,duration=30):
        try:
            svc=self.service();r=svc.freebusy().query(body={'timeMin':start,'timeMax':end,'timeZone':self.timezone,'items':[{'id':'primary'}]}).execute();busy=r.get('calendars',{}).get('primary',{}).get('busy',[])
        except Exception as e:
            raise RuntimeError(f"Google Calendar unreachable (offline): {e}")
        s=datetime.fromisoformat(start.replace('Z','+00:00'));e=datetime.fromisoformat(end.replace('Z','+00:00'));slots=[];cur=s
        intervals=[(datetime.fromisoformat(x['start'].replace('Z','+00:00')),datetime.fromisoformat(x['end'].replace('Z','+00:00'))) for x in busy]
        while cur+timedelta(minutes=duration)<=e and len(slots)<12:
            endslot=cur+timedelta(minutes=duration)
            if not any(cur<b and endslot>a for a,b in intervals):slots.append({'start':cur.isoformat(),'end':endslot.isoformat()})
            cur+=timedelta(minutes=30)
        return slots
    def create_event(self,title,start,end,location='',description='',attendees=None):
        body={'summary':title,'start':{'dateTime':start,'timeZone':self.timezone},'end':{'dateTime':end,'timeZone':self.timezone},'location':location,'description':description,'attendees':[{'email':x} for x in (attendees or []) if x]}
        try:
            return self.service().events().insert(calendarId='primary',body=body,sendUpdates='all' if attendees else 'none').execute()
        except Exception as e:
            raise RuntimeError(f"Google Calendar unreachable (offline): {e}")
