from config import settings
from google_auth import GoogleAuth

if __name__=='__main__':
    print('MailPilot Pro - Google authorization')
    auth=GoogleAuth(settings.credentials_path,settings.token_path,settings.scopes)
    auth.credentials(interactive=True)
    print('Google authorization completed. You can now run START_MAILPILOT.bat')
