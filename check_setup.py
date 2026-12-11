import sys
from config import settings
from db import Database
from google_auth import GoogleAuth
from ollama_service import Ollama

def main():
    fails=0;print('MailPilot Pro v6 - setup check');print('-'*58);print('[OK] Python',sys.version.split()[0])
    if settings.credentials_path.exists():print('[OK] credentials.json exists')
    else:print('[FAIL] credentials.json missing');fails+=1
    auth=GoogleAuth(settings.credentials_path,settings.token_path,settings.scopes)
    print('[OK] Google authorized' if auth.authorized() else '[WARN] Google not authorized yet; run FIRST_RUN.bat')
    try:
        o=Ollama(settings.ollama_url,settings.fast_model,settings.deep_model,settings.embed_model,settings.fast_timeout,settings.deep_timeout,settings.ai_context);v=o.version();print('[OK] Ollama',v.get('version',''))
        for name in (settings.fast_model,settings.deep_model,settings.embed_model):
            if o.model_exists(name):print('[OK] Model:',name)
            else:print('[FAIL] Missing model:',name);fails+=1
        if o.model_exists(settings.embed_model):print('[OK] Embeddings:',len(o.embed(['health check'])[0]),'dimensions')
    except Exception as e:print('[FAIL] Ollama:',e);fails+=1
    Database(settings.database_path);print('[OK] Database ready:',settings.database_path)
    print('-'*58);print('READY' if not fails else f'{fails} blocking problem(s)');return 1 if fails else 0
if __name__=='__main__':raise SystemExit(main())
