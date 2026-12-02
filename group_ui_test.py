import asyncio, requests, uuid, re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pymongo import MongoClient
from playwright.async_api import async_playwright
BASE = "https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com"
API = BASE + "/api"
env = {}
for l in open("/dev/shm/emergent/app.env"):
    if "=" in l:
        k, v = l.strip().split("=", 1); env[k.replace("export ", "")] = v.strip('"').strip("'")
PW = env["ADMIN_PASSWORD"]
db = MongoClient('mongodb://localhost:27017')['test_database']
IST = ZoneInfo('Europe/Istanbul')
H = {'Authorization': 'Bearer ' + requests.post(API + '/auth/login', json={'login': 'cagandenizer88@gmail.com', 'password': PW}).json()['access_token']}
prods = sorted([p for p in requests.get(API + '/products').json() if p.get('in_stock', True) and (p.get('stock_qty') is None or p['stock_qty'] > 5)], key=lambda p: -p['price'])
o = requests.post(API + '/orders', json={'items': [{'product_id': prods[0]['id'], 'qty': 1}], 'customer_name': 'TEST_ Selin Aydin', 'phone': '05329876543', 'address': 'Tuzla Marina B pontonu 4', 'payment_method': 'card', 'terms_accepted': True}).json()
print('order', o)
tmpl = db.orders.find_one({'status': 'delivered', 'customer_name': {'$regex': '^TEST_'}}, {'_id': 0})
yd = datetime.now(IST).date() - timedelta(days=1)
yc = datetime(yd.year, yd.month, yd.day, 12, 0, tzinfo=IST).isoformat()
inj = []
for no, st in ((99001, 'delivered'), (99002, 'new')):
    d = dict(tmpl); d.update({'id': str(uuid.uuid4()), 'order_no': no, 'status': st, 'created_at': yc, 'stock_reserved': False}); db.orders.insert_one(d); inj.append(d['id'])
stats = requests.get(API + '/admin/orders/stats', headers=H).json(); print(stats)
async def main():
    async with async_playwright() as p:
        try: b = await p.chromium.launch()
        except Exception: b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1280, "height": 900}, timezone_id="Europe/Istanbul"); pg = await ctx.new_page()
        errs = []
        pg.on("request", lambda r: ("group=" in r.url and "start" in r.url) and print("REQ", r.url.split("/api/")[-1]))
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("response", lambda r: r.status >= 400 and errs.append(f"{r.status} {r.url}"))
        await pg.goto(BASE + "/api/panel/"); await pg.wait_for_timeout(5000)
        ins = pg.locator("input")
        await ins.nth(0).fill("cagandenizer88@gmail.com"); await ins.nth(1).fill(PW)
        await pg.get_by_text("Giriş", exact=False).last.click(); await pg.wait_for_timeout(5000)
        print('URL', pg.url)
        for g in ('pending', 'delivered', 'cancelled'):
            c = pg.locator(f'[data-testid="order-filter-{g}"]')
            print(g, 'chip count', await c.count(), (await c.first.inner_text()) if await c.count() else None)
        async def nums():
            t = await pg.inner_text('body'); return sorted(set(re.findall(r'#(\d{4,5})', t)))
        print('pending list', await nums())
        await pg.locator('[data-testid="order-filter-delivered"]').first.click(); await pg.wait_for_timeout(2500)
        print('delivered list', await nums()); await pg.screenshot(path='/tmp/g_del.png')
        await pg.locator('[data-testid="order-filter-cancelled"]').first.click(); await pg.wait_for_timeout(2500)
        print('cancelled list', await nums())
        await pg.locator('[data-testid="order-filter-pending"]').first.click(); await pg.wait_for_timeout(2500)
        print('pending list again', await nums()); await pg.screenshot(path='/tmp/g_pend.png')
        await pg.locator('[data-testid="open-reports-button"]').first.click(); await pg.wait_for_timeout(2500)
        await pg.locator('[data-testid="report-preset-yesterday"]').first.click(); await pg.wait_for_timeout(3000)
        ro = pg.locator('[data-testid="report-orders"]')
        print('report-orders count', await ro.count())
        t = await ro.first.inner_text() if await ro.count() else ''
        print('report orders text', t[:500].replace('\n', ' | '))
        print('99001' in t, '99002' in t)
        await pg.screenshot(path='/tmp/g_rep.png', full_page=True)
        print('ERRS', errs[:10])
        await b.close()
try:
    asyncio.run(main())
finally:
    print('deleted', db.orders.delete_many({'id': {'$in': inj}}).deleted_count)
    print('cancel', requests.patch(API + f"/admin/orders/{o['id']}/status", json={'status': 'cancelled'}, headers=H).status_code)
