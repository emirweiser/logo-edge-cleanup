import os, time, requests, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pymongo import MongoClient
env = dict(l.strip().split('=', 1) for l in open('/dev/shm/emergent/app.env') if '=' in l)
pw = env.get('ADMIN_PASSWORD', '').strip('"')
BASE = 'https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com/api'
db = MongoClient('mongodb://localhost:27017')['test_database']
IST = ZoneInfo('Europe/Istanbul')
res = []
def chk(name, ok, extra=''):
    res.append(ok); print(('PASS ' if ok else 'FAIL ') + name, extra if not ok else '')

r = requests.post(BASE + '/auth/login', json={'login': 'cagandenizer88@gmail.com', 'password': pw})
H = {'Authorization': 'Bearer ' + r.json()['access_token']}
G = lambda **p: requests.get(BASE + '/admin/orders', params=p, headers=H)

st0 = requests.get(BASE + '/admin/settings', headers=H).json()
print('settings', {k: st0.get(k) for k in ('is_open', 'auto_hours', 'min_order')})
restore = {}
if st0.get('auto_hours'):
    restore['auto_hours'] = True
    requests.put(BASE + '/admin/settings', json={'auto_hours': False}, headers=H)
if not requests.get(BASE + '/settings').json().get('is_open'):
    restore['is_open'] = st0.get('is_open')
    requests.put(BASE + '/admin/settings', json={'is_open': True}, headers=H)
time.sleep(1)
prods = [p for p in requests.get(BASE + '/products').json() if p.get('in_stock', True) and (p.get('stock_qty') is None or p['stock_qty'] > 5)]
prods = sorted(prods, key=lambda p: p['price'], reverse=True)
print('products', len(prods), prods[0]['name'], prods[0]['price'])
created = []
for i, nm in enumerate(['TEST_ Ahmet Yilmaz', 'TEST_ Elif Demir', 'TEST_ Can Ozkan']):
    o = requests.post(BASE + '/orders', json={'items': [{'product_id': prods[0]['id'], 'qty': 1}], 'customer_name': nm, 'phone': '05321234567', 'address': 'Tuzla Marina A pontonu 12', 'payment_method': 'cash', 'terms_accepted': True})
    print(o.status_code, o.text[:150])
    created.append(o.json())
ids = [c['id'] for c in created]
try:
    chk('create 3 orders', all('id' in c for c in created))
    p1 = requests.patch(BASE + f'/admin/orders/{ids[0]}/status', json={'status': 'delivered'}, headers=H)
    p2 = requests.patch(BASE + f'/admin/orders/{ids[1]}/status', json={'status': 'cancelled'}, headers=H)
    chk('patch statuses', p1.status_code == 200 and p2.status_code == 200, (p1.text, p2.text))
    new_id, del_id, can_id = ids[2], ids[0], ids[1]

    pend = G(group='pending').json()
    chk('pending contains new', new_id in [o['id'] for o in pend])
    chk('pending statuses only open', all(o['status'] in ('new', 'preparing', 'on_the_way') for o in pend))
    nos = [o['order_no'] for o in pend]
    chk('pending sorted asc', nos == sorted(nos), nos)
    chk('pending excludes delivered/cancelled test', del_id not in [o['id'] for o in pend] and can_id not in [o['id'] for o in pend])
    d = G(group='delivered').json()
    chk('delivered includes test', del_id in [o['id'] for o in d])
    chk('delivered only delivered', all(o['status'] == 'delivered' for o in d))
    today = datetime.now(IST).date()
    chk('delivered only today', all(datetime.fromisoformat(o['created_at']).astimezone(IST).date() == today for o in d))
    c = G(group='cancelled').json()
    chk('cancelled includes test', can_id in [o['id'] for o in c])
    chk('cancelled only cancelled', all(o['status'] == 'cancelled' for o in c))
    dn = [o['order_no'] for o in d]; chk('delivered sorted asc', dn == sorted(dn))

    # day reset
    yday = today - timedelta(days=1)
    ycreated = datetime(yday.year, yday.month, yday.day, 12, 0, tzinfo=IST).isoformat()
    db.orders.delete_many({'order_no': {'$in': [99001, 99002]}, 'customer_name': {'$regex': '^TEST_'}})
    base_doc = db.orders.find_one({'id': del_id}, {'_id': 0})
    inj = []
    for no, stt in ((99001, 'delivered'), (99002, 'new')):
        doc = dict(base_doc); doc.update({'id': str(uuid.uuid4()), 'order_no': no, 'status': stt, 'created_at': ycreated, 'stock_reserved': False})
        db.orders.insert_one(doc); inj.append(doc['id'])
    d = G(group='delivered').json()
    chk('delivered today excludes 99001', 99001 not in [o['order_no'] for o in d])
    pend = G(group='pending').json()
    chk('pending includes 99002', 99002 in [o['order_no'] for o in pend])
    chk('pending still sorted', [o['order_no'] for o in pend] == sorted(o['order_no'] for o in pend))
    a = G(group='all', start=yday.isoformat(), end=yday.isoformat()).json()
    nn = [o['order_no'] for o in a]
    chk('all yday includes both', 99001 in nn and 99002 in nn, nn)
    chk('all yday excludes today test', new_id not in [o['id'] for o in a])
    monday = today - timedelta(days=today.weekday())
    s = monday if yday >= monday else today - timedelta(days=7)
    w = G(group='delivered', start=s.isoformat(), end=today.isoformat()).json()
    chk('delivered week range includes 99001', 99001 in [o['order_no'] for o in w] and del_id in [o['id'] for o in w])
    chk('delivered week range excludes 99002 (new)', 99002 not in [o['order_no'] for o in w])
    # 4 stats
    stt = requests.get(BASE + '/admin/orders/stats', headers=H).json()
    print(stt)
    chk('stats keys', all(k in stt for k in ('pending', 'delivered_today', 'cancelled_today')))
    chk('stats pending count', stt['pending'] == len(G(group='pending').json()), (stt['pending']))
    chk('stats delivered_today', stt['delivered_today'] == len(G(group='delivered').json()))
    chk('stats cancelled_today', stt['cancelled_today'] == len(G(group='cancelled').json()))
    lg = G(status='new')
    chk('legacy status=new', lg.status_code == 200 and all(o['status'] == 'new' for o in lg.json()) and len(lg.json()) > 0)
    chk('legacy no params', G().status_code == 200)
    chk('invalid start -> 400', G(group='all', start='garbage').status_code == 400)
    chk('invalid end -> 400', G(group='delivered', end='2025-13-45').status_code == 400)
    chk('invalid group -> 422', G(group='bogus').status_code == 422)
    chk('no auth -> 401', requests.get(BASE + '/admin/orders', params={'group': 'pending'}).status_code in (401, 403))
finally:
    if 'inj' in dir() or True:
        r = db.orders.delete_many({'order_no': {'$in': [99001, 99002]}, 'id': {'$in': locals().get('inj', [])}})
        print('deleted injected', r.deleted_count)
    # cancel remaining new test order
    if len(ids) == 3:
        o = requests.get(BASE + f'/orders/{ids[2]}/status').json()
        if o.get('status') in ('new', 'preparing', 'on_the_way'):
            print('cancel leftover', requests.patch(BASE + f'/admin/orders/{ids[2]}/status', json={'status': 'cancelled'}, headers=H).status_code)
    if restore:
        body = {}
        if 'auto_hours' in restore: body['auto_hours'] = True
        if 'is_open' in restore: body['is_open'] = restore['is_open']
        print('restore', requests.put(BASE + '/admin/settings', json=body, headers=H).status_code)
    print('TOTAL', sum(res), '/', len(res))
