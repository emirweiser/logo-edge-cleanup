import os, re, time, requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

BASE = "https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com/api"
LOG = "/var/log/supervisor/backend.err.log"
pw = None
for l in open("/dev/shm/emergent/app.env"):
    if l.startswith("ADMIN_PASSWORD="):
        pw = l.split("=", 1)[1].strip().strip('"').strip("'")
res = []


def chk(name, ok, info=""):
    res.append(ok)
    print(("PASS" if ok else "FAIL"), name, info)


def log_size():
    return os.path.getsize(LOG)


def log_since(pos):
    with open(LOG, "rb") as f:
        f.seek(pos)
        return f.read().decode(errors="ignore")


r = requests.post(f"{BASE}/auth/login", json={"login": "cagandenizer88@gmail.com", "password": pw})
chk("login", r.status_code == 200)
H = {"Authorization": "Bearer " + r.json()["access_token"]}


def get_adm():
    return requests.get(f"{BASE}/admin/settings", headers=H).json()


def put(over):
    cur = get_adm()
    body = {k: v for k, v in cur.items() if k not in ("banner_url", "manual_open")}
    body.update(over)
    return requests.put(f"{BASE}/admin/settings", headers=H, json=body)


orig = get_adm()
print("orig", {k: orig[k] for k in ("notification_email", "auto_hours", "open_time", "close_time", "is_open", "manual_open")})
oid = None
prod = None
try:
    # A
    pos = log_size()
    r = put({"notification_email": "delivered@resend.dev"})
    chk("A2 put", r.status_code == 200 and r.json()["notification_email"] == "delivered@resend.dev", r.text[:100])
    chk("A2 get", get_adm()["notification_email"] == "delivered@resend.dev")
    r = requests.post(f"{BASE}/admin/settings/test-email", headers=H)
    chk("A3 test-email", r.status_code == 200 and r.json() == {"sent": True, "to": "delivered@resend.dev"}, r.text)
    chk("A3 no log failure", "Email send failed" not in log_since(pos))

    prods = requests.get(f"{BASE}/admin/products", headers=H).json()
    cands = [p for p in prods if p.get("in_stock", True) and not p.get("deleted") and (p.get("stock_qty") is None or p["stock_qty"] >= 3)]
    prod = cands[0]
    print("product", prod["name"], prod.get("stock_qty"))
    pos = log_size()
    r = requests.post(f"{BASE}/orders", json={"items": [{"product_id": prod["id"], "qty": 1}], "customer_name": "TEST_ Ayşe Yılmaz", "phone": "05321234567",
                                              "address": "TEST_ Tuzla Marina A pontonu 12", "payment_method": "cash", "terms_accepted": True})
    chk("A4 order", r.status_code == 200, r.text[:200])
    if r.status_code == 200:
        oid = r.json()["id"]
    time.sleep(6)
    lg = log_since(pos)
    chk("A4 no email fail after order", "Email send failed" not in lg and "Email failed" not in lg, lg[-300:] if "fail" in lg.lower() else "")
    print("order log tail:", [l for l in lg.splitlines() if "mail" in l.lower()][-5:])

    # B
    ist = datetime.now(ZoneInfo("Europe/Istanbul"))
    print("Istanbul now", ist.strftime("%H:%M"))
    f = lambda d: d.strftime("%H:%M")
    out_o, out_c = f(ist + timedelta(hours=2)), f(ist + timedelta(hours=4))
    r = put({"auto_hours": True, "open_time": out_o, "close_time": out_c, "is_open": True})
    chk("B1 put outside", r.status_code == 200 and r.json()["is_open"] is False, r.text[:200])
    time.sleep(11)
    s = requests.get(f"{BASE}/settings").json()
    chk("B1 public is_open false", s["is_open"] is False, str(s.get("is_open")))
    r = requests.post(f"{BASE}/orders", json={"items": [{"product_id": prod["id"], "qty": 1}], "customer_name": "TEST_ Closed", "phone": "05321234567",
                                              "address": "TEST_ Tuzla Marina", "payment_method": "cash", "terms_accepted": True})
    chk("B1 order rejected 400", r.status_code == 400, r.text[:150])
    if r.status_code == 200:
        requests.patch(f"{BASE}/admin/orders/{r.json()['id']}/status", headers=H, json={"status": "cancelled"})

    # B2 inside
    r = put({"auto_hours": True, "open_time": f(ist - timedelta(hours=2)), "close_time": f(ist + timedelta(hours=2))})
    chk("B2 inside normal", r.json()["is_open"] is True)
    # overnight range containing now: open = now-1h, close = now+1h crossing midnight or not; build explicit overnight cases
    # overnight containing now: open = now+2h (later today/wrap), close = now+1h  -> wraps, now is outside? open>close: inside if cur>=o or cur<c. now outside.
    r = put({"open_time": f(ist + timedelta(hours=2)), "close_time": f(ist + timedelta(hours=1))})
    # open=now+2h, close=now+1h -> range spans ~23h wrapping, now is inside iff not in [close, open) ; now < close(+1h) wrap... compute expected
    def exp(o, c):
        cur = ist.hour * 60 + ist.minute
        oo = int(o[:2]) * 60 + int(o[3:]); cc = int(c[:2]) * 60 + int(c[3:])
        if oo == cc: return True
        return oo <= cur < cc if oo < cc else (cur >= oo or cur < cc)
    o_, c_ = f(ist + timedelta(hours=2)), f(ist + timedelta(hours=1))
    chk("B2 wrap case (23h range) ", r.json()["is_open"] == exp(o_, c_), f"{o_}-{c_} got {r.json()['is_open']}")
    r = put({"open_time": f(ist - timedelta(hours=1)), "close_time": f(ist - timedelta(hours=2))})
    o_, c_ = f(ist - timedelta(hours=1)), f(ist - timedelta(hours=2))
    chk("B2 overnight inside", r.json()["is_open"] == exp(o_, c_) == True, f"{o_}-{c_} got {r.json()['is_open']}")
    # fixed 22:00-03:00
    r = put({"open_time": "22:00", "close_time": "03:00"})
    chk("B2 22:00-03:00", r.json()["is_open"] == exp("22:00", "03:00"), f"ist {f(ist)} got {r.json()['is_open']}")
    # equal times
    r = put({"open_time": "10:00", "close_time": "10:00"})
    chk("B2 equal times -> open", r.json()["is_open"] is True)
    # public after 11s
    r = put({"open_time": f(ist - timedelta(hours=2)), "close_time": f(ist + timedelta(hours=2))})
    time.sleep(11)
    chk("B2 public open true", requests.get(f"{BASE}/settings").json()["is_open"] is True)

    # B3 invalid
    for bad in ("25:00", "9:00", "12:60", "abc"):
        r = put({"open_time": bad})
        chk(f"B3 invalid open {bad} 422", r.status_code == 422, str(r.status_code))
    r = put({"close_time": "25:00"})
    chk("B3 invalid close 422", r.status_code == 422)

    # B4
    r = put({"auto_hours": False, "is_open": True})
    chk("B4 setup manual true", r.json()["manual_open"] is True and r.json()["is_open"] is True)
    r = put({"auto_hours": True, "is_open": False, "open_time": f(ist - timedelta(hours=2)), "close_time": f(ist + timedelta(hours=2))})
    j = r.json()
    chk("B4 auto+is_open=false keeps manual_open True", j["manual_open"] is True and j["is_open"] is True, f"{j['manual_open']} {j['is_open']}")
    r = put({"auto_hours": False, "is_open": True})
    chk("B4 auto off -> manual", r.json()["is_open"] is True)
    # manual closed
    r = put({"auto_hours": False, "is_open": False})
    chk("B4 manual false", r.json()["is_open"] is False and r.json()["manual_open"] is False)
    r = put({"auto_hours": True, "is_open": True, "open_time": f(ist - timedelta(hours=2)), "close_time": f(ist + timedelta(hours=2))})
    chk("B4 auto on keeps manual False but is_open by schedule", r.json()["manual_open"] is False and r.json()["is_open"] is True)
    r = put({"auto_hours": False, "is_open": False})
    chk("B4 auto off returns manual False", r.json()["is_open"] is False)
finally:
    # cleanup
    if oid:
        r = requests.patch(f"{BASE}/admin/orders/{oid}/status", headers=H, json={"status": "cancelled"})
        print("cancel order", r.status_code)
        if prod:
            after = [p for p in requests.get(f"{BASE}/admin/products", headers=H).json() if p["id"] == prod["id"]][0]
            print("stock before/after cancel", prod.get("stock_qty"), after.get("stock_qty"), "in_stock", after.get("in_stock"))
            chk("A4 stock restored", after.get("stock_qty") == prod.get("stock_qty") and after.get("in_stock") == prod.get("in_stock"))
    r = put({"notification_email": orig["notification_email"], "auto_hours": False, "is_open": True,
             "open_time": orig["open_time"], "close_time": orig["close_time"]})
    print("restore", r.status_code, {k: r.json().get(k) for k in ("notification_email", "auto_hours", "is_open", "manual_open", "open_time", "close_time")})
    # C
    for p in ("/panel", "/shop"):
        r = requests.get(BASE + p)
        extra = ""
        if p == "/shop":
            extra = "Çalışma saatleri" in r.text
        chk(f"C {p}", r.status_code == 200, f"{r.status_code} hours_text={extra}")
    r = requests.post(f"{BASE}/auth/login", json={"login": "çağandeniz", "password": pw})
    chk("C login username", r.status_code == 200)
    print(sum(res), "/", len(res))
