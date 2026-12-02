import os, time, requests, re, json
from pymongo import MongoClient
env = dict(l.strip().split('=',1) for l in open('/dev/shm/emergent/app.env') if '=' in l)
pw = env.get('ADMIN_PASSWORD','').strip('"')
BASE = 'https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com/api'
S = requests.Session()
r = S.post(f"{BASE}/auth/login", json={"login":"cagandenizer88@gmail.com","password":pw}); print("login", r.status_code)
tok = r.json().get("token") or r.json().get("access_token"); H={"Authorization":f"Bearer {tok}"}
db = MongoClient("mongodb://localhost:27017")["test_database"]
print("pre products (non-deleted):", db.products.count_documents({"deleted":{"$ne":True}}), "TEST pre:", db.products.count_documents({"name":{"$regex":"^(Test Ürün |Big )"}}))
def upload(p):
    with open(p,'rb') as f:
        r = S.post(f"{BASE}/admin/import", headers=H, files={"file":(os.path.basename(p),f,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}, data={"gen_images":"0"})
    print("upload", p, r.status_code, r.text[:200]); return r.json()
def poll(jid, maxt=100):
    t0=time.time()
    while time.time()-t0<maxt:
        j = S.get(f"{BASE}/admin/import/{jid}", headers=H).json()
        if j["status"]=="done": return j
        time.sleep(2)
    return j
import sys
step = sys.argv[1]
if step=="1":
    j0=upload("/tmp/test_1500.xlsx"); assert j0["total"]==1500
    t=time.time(); j=poll(j0["id"]); print("took",time.time()-t)
    print(j["status"], j["processed"], j["counts"], len(j["results"]), j["total"])
    print("db test count", db.products.count_documents({"name":{"$regex":"^Test Ürün ","$options":""},"deleted":{"$ne":True}}))
    print("exists 1499:", db.products.count_documents({"name":"Test Ürün 1499"}))
    ap = S.get(f"{BASE}/admin/products", headers=H).json(); print("admin/products len", len(ap), any(p["name"]=="Test Ürün 1499" for p in ap))
if step=="2":
    j0=upload("/tmp/test_1500.xlsx")
    j=poll(j0["id"]); print(j["status"], j["processed"], j["counts"], len(j["results"]), j["total"])
    print("db test count", db.products.count_documents({"name":{"$regex":"^Test Ürün "}}), "dup 1499:", db.products.count_documents({"name":"Test Ürün 1499"}))
if step=="3":
    j0=upload("/tmp/test_20500.xlsx"); print("total", j0["total"])
    t0=time.time(); last=0
    for i in range(12):
        time.sleep(10); j=S.get(f"{BASE}/admin/import/{j0['id']}", headers=H).json()
        print(int(time.time()-t0), j["status"], j["processed"], j["counts"])
    print("rate", j["processed"]/(time.time()-t0)); print("jid", j0["id"])
if step=="4":
    for u in ["/panel","/shop"]:
        print(u, S.get(BASE+u).status_code)
