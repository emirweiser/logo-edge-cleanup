import asyncio, json, time, shutil, urllib.request
from playwright.async_api import async_playwright

BASE = "https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com"
env = {}
for l in open("/dev/shm/emergent/app.env"):
    if "=" in l:
        k, v = l.strip().split("=", 1)
        env[k.replace("export ", "")] = v.strip('"').strip("'")
PW = env["ADMIN_PASSWORD"]
USER = "çağandeniz"
CHROME = "/usr/bin/google-chrome"
UD = "/tmp/pw_profile"
shutil.rmtree(UD, ignore_errors=True)

INIT = """
window.__notifs = [];
(function(){
  const Orig = window.Notification;
  if (!Orig) { window.__noNotif = true; return; }
  const P = new Proxy(Orig, { construct(t, args){ window.__notifs.push({title: args[0], opts: args[1]||null, t: Date.now()}); return Reflect.construct(t, args); } });
  window.Notification = P;
})();
"""


def http(method, path, body=None, token=None):
    req = urllib.request.Request(BASE + "/api" + path, method=method, data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "Mozilla/5.0")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


async def ls_keys(pg):
    return await pg.evaluate("""() => { const o={}; for (let i=0;i<localStorage.length;i++){const k=localStorage.key(i); let v=localStorage.getItem(k); o[k]=(/pass|token/i.test(k))?('<len '+(v||'').length+'>'):v;} return o; }""")


async def login_vals(pg):
    await pg.wait_for_selector("[data-testid=login-email-input]", timeout=20000)
    await pg.wait_for_timeout(2500)
    u = await pg.input_value("[data-testid=login-email-input]")
    p = await pg.input_value("[data-testid=login-password-input]")
    return u, ("<len %d match=%s>" % (len(p), p == PW))


async def main():
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(UD, headless=True, viewport={"width": 1280, "height": 900}, args=["--no-sandbox"], executable_path=CHROME)
        await ctx.grant_permissions(["notifications"], origin=BASE)
        await ctx.add_init_script(INIT)
        bad = []
        fonts_reqs = []
        pg = await ctx.new_page()
        pg.on("response", lambda r: (r.status >= 400 and bad.append(f"{r.status} {r.url}")) or (".ttf" in r.url and fonts_reqs.append(f"{r.status} {r.url}")))
        pg.on("pageerror", lambda e: bad.append("PAGEERR " + str(e)[:200]))
        # ---- Part 2 + 1
        await pg.goto(BASE + "/api/panel/login")
        print("fresh login vals:", await login_vals(pg))
        await pg.fill("[data-testid=login-email-input]", USER)
        await pg.fill("[data-testid=login-password-input]", PW)
        cb = pg.locator("[data-testid=login-remember-checkbox]")
        print("checkbox aria-checked:", await cb.get_attribute("aria-checked"))
        await pg.click("[data-testid=login-submit-button]")
        await pg.wait_for_url("**/orders**", timeout=20000)
        await pg.wait_for_timeout(4000)
        print("URL after login:", pg.url)
        print("localStorage after login:", await ls_keys(pg))
        await pg.screenshot(path="/tmp/f_orders.png")
        # icons
        fl = await pg.evaluate("""async () => { await document.fonts.ready; const r=[]; document.fonts.forEach(f=>r.push(f.family+':'+f.status)); return {faces:r, ion: document.fonts.check('16px ionicons')||document.fonts.check('16px Ionicons')}; }""")
        print("fonts:", fl)
        print("ttf requests:", fonts_reqs)
        # glyph check: find elements with ionicons font
        g = await pg.evaluate("""() => { const out=[]; document.querySelectorAll('div,span').forEach(e=>{const ff=getComputedStyle(e).fontFamily; if(/ionicons/i.test(ff) && e.textContent.trim()) out.push(e.textContent.trim().charCodeAt(0).toString(16));}); return out.slice(0,30); }""")
        print("ionicon glyph codepoints (count %d):" % len(g), g)
        # tab bar
        tabs = await pg.evaluate("""() => [...document.querySelectorAll('[role=tab]')].map(t=>t.innerText.replace(/\\n/g,'|'))""")
        print("tabs:", tabs)
        # Settings & logout
        await pg.get_by_text("Ayarlar", exact=True).last.click()
        await pg.wait_for_timeout(2500)
        await pg.screenshot(path="/tmp/f_settings.png")
        lg = pg.locator("[data-testid=logout-button]")
        print("logout btn count:", await lg.count())
        await lg.click()
        await pg.wait_for_url("**/login**", timeout=15000)
        print("after logout URL:", pg.url, "prefilled:", await login_vals(pg))
        print("localStorage after logout:", await ls_keys(pg))
        await pg.close()
        pg2 = await ctx.new_page()
        pg2.on("response", lambda r: r.status >= 400 and bad.append(f"{r.status} {r.url}"))
        await pg2.goto(BASE + "/api/panel/login")
        print("new page prefilled:", await login_vals(pg2))
        # full browser restart w/ same profile
        await ctx.close()
        ctx = await p.chromium.launch_persistent_context(UD, headless=True, viewport={"width": 1280, "height": 900}, args=["--no-sandbox"], executable_path=CHROME)
        pg3 = await ctx.new_page()
        await pg3.goto(BASE + "/api/panel/login")
        print("after browser restart prefilled:", await login_vals(pg3))
        print("localStorage after restart:", await ls_keys(pg3))
        await ctx.close()

        # ---- Part 3 notifications
        ctx = await p.chromium.launch_persistent_context(UD, headless=True, viewport={"width": 1280, "height": 900}, args=["--no-sandbox"], executable_path=CHROME)
        await ctx.grant_permissions(["notifications"], origin=BASE)
        await ctx.add_init_script(INIT)
        pg = await ctx.new_page()
        await pg.goto(BASE + "/api/panel/login")
        await login_vals(pg)
        await pg.fill("[data-testid=login-email-input]", USER)
        await pg.fill("[data-testid=login-password-input]", PW)
        await pg.click("[data-testid=login-submit-button]")
        await pg.wait_for_url("**/orders**", timeout=20000)
        await pg.wait_for_timeout(6000)
        print("Notification.permission in page:", await pg.evaluate("Notification.permission"), "preexisting calls:", await pg.evaluate("window.__notifs.length"))
        st, tok = http("POST", "/auth/login", {"login": USER, "password": PW})
        token = tok["access_token"]
        prods = [x for x in http("GET", "/products")[1] if x.get("in_stock", True) and x["price"] >= 1500 and (x.get("stock_qty") or 0) >= 1]
        prod = prods[-1]
        print("using product", prod["name"], prod["price"], prod.get("stock_qty"))
        before = prod.get("stock_qty")
        st, o = http("POST", "/orders", {"items": [{"product_id": prod["id"], "qty": 1}], "customer_name": "TEST_ Ahmet Yılmaz", "phone": "05321234567", "address": "TEST_ Tuzla Marina Pontoon A-12", "payment_method": "cash", "terms_accepted": True})
        print("create order:", st, o)
        oid = o["id"]
        t0 = time.time()
        found = None
        for _ in range(45):
            calls = await pg.evaluate("window.__notifs")
            if calls:
                found = calls
                break
            await asyncio.sleep(1)
        print("notif calls after %.1fs:" % (time.time() - t0), found)
        await pg.screenshot(path="/tmp/f_notif.png")
        st, r = http("PATCH", f"/admin/orders/{oid}/status", {"status": "cancelled"}, token)
        print("cancel:", st, r.get("status") if isinstance(r, dict) else r)
        after = [x for x in http("GET", "/products")[1] if x["id"] == prod["id"]][0]
        print("stock before/after:", before, after.get("stock_qty"))
        await ctx.close()
        print("BAD responses (first pass):", bad)


asyncio.run(main())
