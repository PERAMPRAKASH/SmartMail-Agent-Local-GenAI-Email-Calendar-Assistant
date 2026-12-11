from __future__ import annotations
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

class GoogleAuth:
    def __init__(self,credentials:Path,token:Path,scopes:tuple[str,...]):self.credentials_path=credentials;self.token_path=token;self.scopes=list(scopes)
    def credentials(self,interactive=False):
        if not self.credentials_path.exists():raise FileNotFoundError('credentials.json is missing')
        creds=None
        if self.token_path.exists():
            try:creds=Credentials.from_authorized_user_file(str(self.token_path),self.scopes)
            except:creds=None
        if creds and creds.expired and creds.refresh_token:
            try:creds.refresh(Request())
            except:creds=None
        if (not creds or not creds.valid) and interactive:
            flow=InstalledAppFlow.from_client_secrets_file(str(self.credentials_path),self.scopes);creds=flow.run_local_server(port=0,prompt='consent')
            self.token_path.write_text(creds.to_json(),encoding='utf-8')
        if not creds or not creds.valid:raise RuntimeError('Google is not authorized. Run FIRST_RUN.bat')
        return creds
    def authorized(self):
        try:self.credentials(False);return True
        except:return False
