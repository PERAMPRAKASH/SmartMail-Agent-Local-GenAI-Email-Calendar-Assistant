from __future__ import annotations
import ipaddress,re
from urllib.parse import urlparse

def domain(address:str)->str:return address.rsplit('@',1)[-1].lower().strip('>. ') if '@' in address else ''
def matches(d,e):return d==e or d.endswith('.'+e)
def auth(text,name):
    m=re.search(rf'\b{name}=(pass|fail|softfail|neutral|none|temperror|permerror)\b',text or '',re.I);return m.group(1).lower() if m else 'unknown'
def host(url):
    try:return (urlparse(url).hostname or '').lower()
    except:return ''
def assess(email:dict,trusted:tuple[str,...])->dict:
    d=domain(email.get('sender_email','')); headers=' '.join([email.get('authentication_results',''),email.get('arc_authentication_results',''),email.get('received_spf','')])
    spf,dkim,dmarc=auth(headers,'spf'),auth(headers,'dkim'),auth(headers,'dmarc');score=8;why=[]
    if dmarc=='fail':score+=45;why.append('DMARC failed')
    if spf in {'fail','softfail','permerror'}:score+=24;why.append(f'SPF {spf}')
    if dkim in {'fail','permerror'}:score+=24;why.append(f'DKIM {dkim}')
    trusted_sender=any(matches(d,x.lower()) for x in trusted)
    passes=sum(x=='pass' for x in (spf,dkim,dmarc))
    if trusted_sender and passes:score-=20;why.append('Trusted sender with authentication pass')
    elif passes>=2:score-=10;why.append('Multiple authentication checks passed')
    links=[host(x) for x in email.get('urls',[]) if host(x)]
    if any(_ip(x) for x in links):score+=30;why.append('Link points to an IP address')
    if 'xn--' in d:score+=35;why.append('Punycode sender domain')
    dangerous=('.exe','.msi','.bat','.cmd','.scr','.ps1','.vbs','.js','.iso','.lnk')
    bad=[a.get('filename','') for a in email.get('attachments',[]) if a.get('filename','').lower().endswith(dangerous)]
    if bad:score+=60;why.append('Executable attachment: '+', '.join(bad[:2]))
    text=(email.get('subject','')+' '+email.get('body','')[:3500]).lower()
    if any(x in text for x in ('share your otp','send your password','verify your password','seed phrase')):score+=35;why.append('Requests authentication secrets')
    if any(x in text for x in ('change bank account','wire transfer','gift cards','new bank details')):score+=30;why.append('Unusual financial request')
    score=max(0,min(score,100));level='high_risk' if score>=70 else 'suspicious' if score>=45 else 'caution' if score>=25 else 'verified' if trusted_sender and passes else 'normal'
    return {'sender_domain':d,'auth_spf':spf,'auth_dkim':dkim,'auth_dmarc':dmarc,'risk_score':score,'trust_score':100-score,'threat_level':level,'suspicious':level in {'suspicious','high_risk'},'reasons':why or ['No concrete security risk detected'],'link_domains':sorted(set(links))}
def _ip(value):
    try:ipaddress.ip_address(value);return True
    except:return False
