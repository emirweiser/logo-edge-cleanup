import re, os, sys, requests
from urllib.parse import urljoin

BASE = "https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com"
env = {}
for l in open("/dev/shm/emergent/app.env"):
    if "=" in l:
        k, v = l.strip().split("=", 1)
        env[k.replace("export ", "")] = v.strip('"').strip("'")
PW = env.get("ADMIN_PASSWORD")
EMAIL = "cagandenizer88@gmail.com"
res = []
def chk(n, ok, info=""):
    res.append(ok); print(("PASS" if ok else "FAIL"), n, info)

r = requests.get(f"{BASE}/api/panel")
chk("panel 200 html", r.status_code == 200 and "text/html" in r.headers.get("content-type", ""), f"{r.status_code} {r.headers.get('content-type')}")
srcs = re.findall(r'(?:src|href)="([^"]+)"', r.text)
js = [s for s in srcs if "/_expo/static/js/web/" in s]
chk("script tags to /api/panel/_expo/static/js/web/", len(js) > 0 and all(s.startswith("/api/panel/_expo/static/js/web/") for s in js), str(js))
for s in srcs:
    if s.startswith("data:"): continue
    u = urljoin(BASE + "/api/panel/", s) if not s.startswith("/") else BASE + s
    rr = requests.get(u)
    chk(f"asset {s}", rr.status_code == 200, f"{rr.status_code} {rr.headers.get('content-type')} {len(rr.content)}B")

for p in ["login", "orders"]:
    rr = requests.get(f"{BASE}/api/panel/{p}")
    chk(f"SPA {p}", rr.status_code == 200 and rr.text == r.text, str(rr.status_code))

rr = requests.get(f"{BASE}/api/panel/assets/assets/siparis_alarm.a559b6b50d3ad0dd6fa8ac4c29828877.wav")
chk("wav", rr.status_code == 200 and len(rr.content) > 1000, f"{rr.status_code} {rr.headers.get('content-type')} {len(rr.content)}")

for p in ["..%2F..%2Fserver.py", "../../.env", "%2e%2e/%2e%2e/server.py", "..%2F..%2F.env", "%2e%2e%2f%2e%2e%2fserver.py", "..%2fserver.py"]:
    s = requests.Session()
    req = requests.Request("GET", f"{BASE}/api/panel/{p}").prepare()
    req.url = f"{BASE}/api/panel/{p}"
    rr = s.send(req)
    leak = ("FastAPI" in rr.text and "import" in rr.text) or "MONGO_URL" in rr.text or "JWT" in rr.text
    chk(f"traversal {p}", not leak and (rr.status_code == 404 or "<html" in rr.text.lower()), f"{rr.status_code} {rr.headers.get('content-type')}")

rr = requests.post(f"{BASE}/api/auth/login", json={"login": EMAIL, "password": PW})
chk("login", rr.status_code == 200 and "token" in rr.text or "access_token" in rr.text, str(rr.status_code))
rr = requests.get(f"{BASE}/api/shop")
chk("shop", rr.status_code == 200, str(rr.status_code))
rr = requests.get(f"{BASE}/api/qr.png", params={"data": f"{BASE}/api/shop"})
chk("qr", rr.status_code == 200 and rr.headers.get("content-type") == "image/png" and rr.content[:4] == b"\x89PNG", f"{rr.status_code} {rr.headers.get('content-type')}")
print("ALL" , all(res))
