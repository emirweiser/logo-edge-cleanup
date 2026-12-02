import asyncio, json, time, urllib.request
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

INIT = """
window.__notifs = []; window.__plays = [];
(function(){
  const Orig = window.Notification;
  if (Orig) {
    const P = new Proxy(Orig, { construct(t, args){ window.__notifs.push({title: args[0], opts: args[1]||null, t: Date.now()}); return Reflect.construct(t, args); } });
    window.Notification = P;
  }
  const op = window.Audio && window.Audio.prototype.play;
  if (op) {
    window.Audio.prototype.play = function(){ window.__plays.push({src: this.src, t: Date.now()}); return op.apply(this, arguments); };
  }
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


async def login(pg):
    await pg.goto(BASE + "/api/panel/login")
    await pg.wait_for_selector("[data-testid=login-email-input]", timeout=20000)
    await pg.wait_for_timeout(1500)
    await pg.fill("[data-testid=login-email-input]", USER)
    await pg.fill("[data-testid=login-password-input]", PW)
    await pg.click("[data-testid=login-submit-button]")
    await pg.wait_for_url("**/orders**", timeout=20000)
    await pg.wait_for_timeout(4000)


async def click_test(pg, tag):
    await pg.get_by_text("Ayarlar", exact=True).last.click()
    await pg.wait_for_selector("[data-testid=test-notification-button]", timeout=15000)
    btn = pg.locator("[data-testid=test-notification-button]")
    await btn.scroll_into_view_if_needed()
    await btn.click()
    texts = set()
    for _ in range(12):
        t = await pg.evaluate("document.body.innerText")
        for line in t.splitlines():
            if any(k in line.lower() for k in ["bildirim", "telefonda", "engelli"]):
                texts.add(line.strip())
        await pg.wait_for_timeout(250)
    await pg.screenshot(path=f"/tmp/nb_{tag}.png")
    return sorted(texts)


async def main():
    results = {}
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, executable_path=CHROME, args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        bad = []
        # ---- Part 1 granted
        ctx = await br.new_context(viewport={"width": 1280, "height": 900})
        await ctx.grant_permissions(["notifications"], origin=BASE)
        await ctx.add_init_script(INIT)
        pg = await ctx.new_page()
        pg.on("response", lambda r: r.status >= 400 and bad.append(f"{r.status} {r.url}"))
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await login(pg)
        print("permission:", await pg.evaluate("Notification.permission"), "pre notifs:", await pg.evaluate("window.__notifs.length"), "pre plays:", await pg.evaluate("window.__plays.length"))
        pre_n = await pg.evaluate("window.__notifs.length")
        pre_p = await pg.evaluate("window.__plays.length")
        texts = await click_test(pg, "granted")
        notifs = await pg.evaluate("window.__notifs")
        plays = await pg.evaluate("window.__plays")
        print("P1 toast/text lines:", texts)
        print("P1 notif calls:", notifs[pre_n:])
        print("P1 audio plays:", plays[pre_p:])
        print("P1 pageerrors:", errs)
        ok1 = any("Test Siparişi" in (n["title"] or "") for n in notifs[pre_n:]) and len(plays) > pre_p and any("Test bildirimi gönderildi" in t for t in texts) and not any("telefonda çalışır" in t for t in texts)
        print("PART1 PASS:", ok1)

        # ---- Part 3 regression: new order notification
        before = len(await pg.evaluate("window.__notifs"))
        st, tok = http("POST", "/auth/login", {"login": USER, "password": PW})
        token = tok["access_token"]
        prods = [x for x in http("GET", "/products")[1] if x.get("in_stock", True) and x["price"] >= 1500 and (x.get("stock_qty") or 0) >= 1]
        prod = prods[-1]
        sq = prod.get("stock_qty")
        st, o = http("POST", "/orders", {"items": [{"product_id": prod["id"], "qty": 1}], "customer_name": "TEST_ Mehmet Demir", "phone": "05321234567", "address": "TEST_ Tuzla Marina Pontoon B-7", "payment_method": "cash", "terms_accepted": True})
        print("create order:", st, o.get("id") if isinstance(o, dict) else o)
        oid = o["id"]
        t0 = time.time()
        found = None
        for _ in range(45):
            calls = await pg.evaluate("window.__notifs")
            new = [c for c in calls[before:] if "Test Siparişi" not in (c["title"] or "")]
            if new:
                found = new
                break
            await asyncio.sleep(1)
        print("P3 new-order notif after %.1fs:" % (time.time() - t0), found)
        st, r = http("PATCH", f"/admin/orders/{oid}/status", {"status": "cancelled"}, token)
        print("cancel:", st, r.get("status") if isinstance(r, dict) else r)
        after = [x for x in http("GET", "/products")[1] if x["id"] == prod["id"]][0]
        print("stock before/after:", sq, after.get("stock_qty"))
        print("P3 bad responses:", bad)
        await ctx.close()

        # ---- Part 2 denied
        ctx = await br.new_context(viewport={"width": 1280, "height": 900})
        await ctx.add_init_script(INIT + "\ntry{Object.defineProperty(window.Notification,'permission',{get:()=> 'denied', configurable:true});}catch(e){}")
        pg = await ctx.new_page()
        errs2 = []
        pg.on("pageerror", lambda e: errs2.append(str(e)[:200]))
        await login(pg)
        print("denied permission seen in page:", await pg.evaluate("Notification.permission"))
        texts = await click_test(pg, "denied")
        print("P2 lines:", texts)
        print("P2 notif calls:", await pg.evaluate("window.__notifs"))
        print("P2 pageerrors:", errs2)
        print("PART2 PASS:", any("engelli" in t.lower() for t in texts) and not errs2)
        # still alive?
        print("P2 page alive:", await pg.evaluate("document.body.innerText.length") > 0)
        await br.close()


asyncio.run(main())
