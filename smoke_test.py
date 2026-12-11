from pathlib import Path
import tempfile
from db import Database
from intelligence import instant
from security import assess

def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        db=Database(Path(td)/'test.db')
        email={'id':'1','thread_id':'t','sender_name':'Client','sender_email':'client@example.com','subject':'Please send report by tomorrow','received_at':'2026-07-20T00:00:00+00:00','snippet':'Please send report','body':'Please send the project report by tomorrow.','attachments':[],'labels':[],'urls':[],'authentication_results':'spf=pass dkim=pass dmarc=pass'}
        sec=assess(email,('example.com',));a=instant(email,sec,('Developer',),('Python',));db.upsert_email(email,a);assert db.get_email('1')['request_text'];jid=db.enqueue('reply','1');assert db.get_job(jid)['status']=='pending';db.add_rule({'name':'Client','sender_pattern':'*@example.com'});assert db.rules();db.add_task('1','Send report');assert db.tasks()
    print('Smoke tests passed')
if __name__=='__main__':main()
