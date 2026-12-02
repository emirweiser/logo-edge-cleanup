import asyncio, sys
from playwright.async_api import async_playwright
BASE="https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com"
env={}
for l in open("/dev/shm/emergent/app.env"):
    if "=" in l:
        k,v=l.strip().split("=",1); env[k.replace("export ","")]=v.strip('"').strip("'")
PW=env["ADMIN_PASSWORD"]
async def main():
    async with async_playwright() as p:
        try: b=await p.chromium.launch()
        except Exception as e:
            print("fallback",str(e)[:100]); b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        pg=await b.new_page(viewport={"width":1280,"height":900})
        errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)[:200]))
        pg.on("response",lambda r: r.status>=400 and errs.append(f"{r.status} {r.url}"))
        await pg.goto(BASE+"/api/panel"); await pg.wait_for_timeout(5000)
        await pg.screenshot(path="/tmp/s1.png")
        print("URL",pg.url)
        body=await pg.inner_text("body"); print("BODY1",body[:400].replace("\n"," | "))
        print("hatirla", await pg.get_by_text("Beni hatırla").count())
        inputs=pg.locator("input"); print("inputs",await inputs.count())
        await inputs.nth(0).fill("cagandenizer88@gmail.com")
        await inputs.nth(1).fill(PW)
        await pg.screenshot(path="/tmp/s2.png")
        btn=pg.get_by_text("Giriş",exact=False).last
        await btn.click(); await pg.wait_for_timeout(5000)
        await pg.screenshot(path="/tmp/s3.png")
        print("URL",pg.url)
        print("BODY2",(await pg.inner_text("body"))[:600].replace("\n"," | "))
        await pg.get_by_text("QR",exact=True).last.click(); await pg.wait_for_timeout(3000)
        await pg.screenshot(path="/tmp/s4.png")
        t=await pg.inner_text("body"); print("QRBODY",t[:600].replace("\n"," | "))
        print("LINK_MATCH", (BASE+"/api/shop") in t, [l for l in t.split("\n") if "/api/shop" in l])
        print("imgs",[ (await i.get_attribute("src")) for i in await pg.locator("img").all()])
        print("ERRS",errs[:10])
        await b.close()
asyncio.run(main())
