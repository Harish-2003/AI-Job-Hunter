from getpass import getpass
from main import request
if __name__=='__main__':
    token=getpass('Bot token: ')
    try:
        result=request(f'https://api.telegram.org/bot{token}/getUpdates')
        for u in result.get('result',[]):
            c=u.get('message',{}).get('chat',{})
            if c.get('type')=='private': print('Chat ID:',c['id'])
    except Exception as e: print('Request failed:',type(e).__name__)
