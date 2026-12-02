import asyncio, shutil, json, time
from playwright.async_api import async_playwright
from pymongo import MongoClient
BASE="https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com"
env={}
for l in open("/dev/shm/emergent/app.env"):
    if "=" in l:
        k,v=l.strip().split("=",1); env[k.replace("export ","")]=v.strip('"').strip("'")
PW=env["ADMIN_PASSWORD"]; USER="çağandeniz"
UD="/tmp/pw_wp_profile"; shutil.rmtree(UD,ignore_errors=True)
db=MongoClient("mongodb://localhost:27017")["test_database"]
before={d["endpoint"] for d in db.webpush_subs.find({},{"endpoint":1})}
print("pre-existing subs:",len(before))
async def main():
    async with async_playwright() as p:
        ctx=await p.chromium.launch_persistent_context(UD,headless=True,viewport={"width":1280,"height":900},args=["--no-sandbox"],executable_path="/usr/bin/google-chrome")
        await ctx.grant_permissions(["notifications"],origin=BASE)
        pg=await ctx.new_page()
        reqs=[];bad=[]
        async def onresp(r):
            u=r.url
            if "webpush" in u or "/sw.js" in u: 
                body=""
                try: body=(await r.text())[:150]
                except Exception: pass
                reqs.append((time.time(),r.request.method,r.status,u.replace(BASE,""),body))
            if r.status>=400: bad.append(f"{r.status} {r.request.method} {u}")
        pg.on("response",lambda r: asyncio.ensure_future(onresp(r)))
        pg.on("pageerror",lambda e: bad.append("PAGEERR "+str(e)[:200]))
        await pg.goto(BASE+"/api/panel")
        await pg.wait_for_selector("[data-testid=login-email-input]",timeout=25000)
        print("landed URL:",pg.url)
        await pg.wait_for_timeout(2000)
        print("remember checkbox:",await pg.locator("[data-testid=login-remember-checkbox]").count(), "| Beni hatırla text:", await pg.get_by_text("Beni hatırla").count())
        print("imgs loaded:",await pg.evaluate("[...document.images].map(i=>i.naturalWidth>0)"))
        await pg.screenshot(path="/tmp/wp_login.png")
        await pg.fill("[data-testid=login-email-input]",USER)
        await pg.fill("[data-testid=login-password-input]",PW)
        await pg.click("[data-testid=login-submit-button]")
        await pg.wait_for_url("**/orders**",timeout=20000)
        t0=time.time()
        print("logged in url",pg.url)
        found=None
        for i in range(40):
            new=[d for d in db.webpush_subs.find({},{"_id":0}) if d["endpoint"] not in before]
            if new: found=new; break
            await asyncio.sleep(1)
        print("sub doc appeared after %.1fs (no reload):"%(time.time()-t0), bool(found), [ (d["endpoint"][:60], list(d.keys())) for d in (found or [])])
        for r in reqs: print("REQ +%.1fs"%(r[0]-t0),r[1],r[2],r[3],r[4][:100])
        await pg.wait_for_timeout(1000)
        for d in db.webpush_subs.find({},{"_id":0,"endpoint":1,"created_at":1}): print("DOC",d["endpoint"][:70],d.get("created_at"))
        # step3
        await pg.get_by_text("Ayarlar",exact=True).last.click()
        await pg.wait_for_selector("[data-testid=test-notification-button]",timeout=15000)
        async with pg.expect_response(lambda r:"/admin/webpush/test" in r.url,timeout=30000) as ri:
            await pg.click("[data-testid=test-notification-button]")
        r=await ri.value
        print("webpush/test:",r.status,await r.text())
        await pg.wait_for_timeout(1500)
        body=await pg.evaluate("document.body.innerText")
        print("toast contains 'Kapalıyken bildirim de açık':", "Kapalıyken bildirim de açık" in body)
        import re
        m=re.search(r"[^\n]*Kapalıyken[^\n]*",body); print("toast:",m.group(0) if m else None)
        await pg.screenshot(path="/tmp/wp_settings.png")
        # step4
        await pg.reload(); await pg.wait_for_timeout(4000)
        print("after reload url:",pg.url,"login visible:",await pg.locator("[data-testid=login-email-input]").count())
        await pg.goto(BASE+"/api/panel/products"); await pg.wait_for_timeout(4000)
        print("products url:",pg.url,"login visible:",await pg.locator("[data-testid=login-email-input]").count())
        await pg.screenshot(path="/tmp/wp_products.png")
        print("fonts loaded:",await pg.evaluate("document.fonts.check('16px Ionicons')"))
        print("BAD responses:",bad)
        await ctx.close()
asyncio.run(main())
new=[d["endpoint"] for d in db.webpush_subs.find({},{"endpoint":1}) if d["endpoint"] not in before]
for e in new: db.webpush_subs.delete_one({"endpoint":e})
print("cleaned",len(new),"remaining",db.webpush_subs.count_documents({}))
