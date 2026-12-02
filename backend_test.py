import os, re, requests, sys
env = open('/app/frontend/.env').read()
BASE = re.search(r'EXPO_PUBLIC_BACKEND_URL=(.*)', env).group(1).strip().strip('"') + '/api'
pw = None
for l in open('/dev/shm/emergent/app.env'):
    l=l.strip()
    if l.startswith('export '): l=l[7:]
    if l.startswith('ADMIN_PASSWORD='):
        pw=l.split('=',1)[1].strip().strip('"').strip("'")
assert pw
res=[]
def chk(n,ok,d=''):
    res.append(ok); print(('PASS' if ok else 'FAIL'),n,d)
tok=None
for login in ['cagandenizer88@gmail.com','çağandeniz']:
    r=requests.post(BASE+'/auth/login',json={'login':login,'password':pw},timeout=30)
    chk(f'login {login}',r.status_code==200 and 'access_token' in r.json(),r.status_code)
    if r.status_code==200: tok=r.json()['access_token']
r=requests.post(BASE+'/auth/login',json={'login':'cagandenizer88@gmail.com','password':'WrongPass!123x'},timeout=30)
chk('wrong pw 401',r.status_code==401,r.status_code)
H={'Authorization':'Bearer '+tok}
r=requests.get(BASE+'/auth/me',headers=H,timeout=30); chk('me',r.status_code==200,r.status_code)
r=requests.get(BASE+'/auth/me',timeout=30); chk('me no token rejected',r.status_code in(401,403),r.status_code)
for p in ['/categories','/admin/products','/admin/settings','/settings','/products','/admin/orders','/admin/orders/stats']:
    r=requests.get(BASE+p,headers=H,timeout=30); chk('GET '+p,r.status_code==200,f'{r.status_code} {len(r.content)}b')
r=requests.get(BASE+'/shop',timeout=30); chk('shop html',r.status_code==200 and 'html' in r.headers.get('content-type','').lower(),r.headers.get('content-type'))
r=requests.get(BASE+'/admin/products',timeout=30); chk('admin products no token rejected',r.status_code in(401,403),r.status_code)
sys.exit(0 if all(res) else 1)
