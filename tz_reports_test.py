import asyncio, re, requests
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright
BASE = "https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com"
env = {}
for l in open("/dev/shm/emergent/app.env"):
    if "=" in l:
        k, v = l.strip().split("=", 1); env[k.replace("export ", "")] = v.strip('"').strip("'")
PW = env["ADMIN_PASSWORD"]
IST = ZoneInfo('Europe/Istanbul')
async def run(p, tz, fixed):
    try: b = await p.chromium.launch()
    except Exception: b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = await b.new_context(viewport={"width":1280,"height":900}, timezone_id=tz); pg = await ctx.new_page()
    if fixed: await pg.clock.set_fixed_time(fixed)
    now = fixed or datetime.now(timezone.utc)
    ist = now.astimezone(IST).date()
    exp = {'today': (ist, ist), 'yesterday': (ist - timedelta(days=1),)*2}
    wk = ist - timedelta(days=ist.weekday())
    reqs = []; errs = []
    pg.on("request", lambda r: ("/admin/reports/sales" in r.url or "/admin/orders" in r.url) and reqs.append(r.url.split("/api/")[-1]))
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("response", lambda r: r.status >= 400 and errs.append(f"{r.status} {r.url}"))
    await pg.goto(BASE + "/api/panel/"); await pg.wait_for_timeout(5000)
    ins = pg.locator("input")
    await ins.nth(0).fill("cagandenizer88@gmail.com"); await ins.nth(1).fill(PW)
    await pg.get_by_text("Giriş", exact=False).last.click(); await pg.wait_for_timeout(5000)
    browser_now = await pg.evaluate("new Date().toString()")
    print(f"\n=== tz={tz} fixed={fixed} browser_now={browser_now} IST today={ist}")
    # orders chips
    for g in ('pending','delivered','cancelled'):
        reqs.clear()
        c = pg.locator(f'[data-testid="order-filter-{g}"]')
        await c.first.click(); await pg.wait_for_timeout(2000)
        print(' chip', g, 'reqs', reqs[-2:])
    await pg.locator('[data-testid="open-reports-button"]').first.click(); await pg.wait_for_timeout(2500)
    ok = True
    for preset in ('yesterday','today','week'):
        loc = pg.locator(f'[data-testid="report-preset-{preset}"]')
        if not await loc.count(): print(' no preset', preset); continue
        reqs.clear()
        # click another first to force a refetch
        other = 'week' if preset!='week' else 'today'
        await pg.locator(f'[data-testid="report-preset-{other}"]').first.click(); await pg.wait_for_timeout(1500)
        reqs.clear()
        await loc.first.click(); await pg.wait_for_timeout(3000)
        sales = [r for r in reqs if 'reports/sales' in r]; ords = [r for r in reqs if 'group=all' in r]
        rng = await pg.locator('[data-testid="report-range"]').first.inner_text()
        print(' preset', preset, 'sales', sales[-1:], 'orders', ords[-1:], 'range label', rng)
        if preset in exp:
            s, e = [d.isoformat() for d in exp[preset]]
        else:
            s, e = wk.isoformat(), ist.isoformat()
        good = bool(sales) and s in sales[-1] and e in sales[-1]
        good2 = bool(ords) and (f"start={s}" in ords[-1] and f"end={e}" in ords[-1])
        print('  expected', s, e, 'sales_ok', good, 'orders_ok', good2); ok &= good and good2
    print(' errs', errs[:5], 'RESULT', 'PASS' if ok else 'FAIL')
    await b.close()
async def main():
    async with async_playwright() as p:
        for tz in ('UTC','America/New_York'):
            await run(p, tz, None)
        n = datetime.now(timezone.utc)
        await run(p, 'UTC', n.replace(hour=22, minute=30))
        await run(p, 'America/New_York', n.replace(hour=2, minute=0))
asyncio.run(main())
