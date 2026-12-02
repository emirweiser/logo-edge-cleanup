import os, time, requests, re
from pymongo import MongoClient
base = "https://logo-edge-cleanup--14ma0sq0.preview.emergentagent.com/api"
env = {}
for l in open('/dev/shm/emergent/app.env'):
    if '=' in l:
        k, v = l.strip().split('=', 1); env[k] = v.strip('"\'')
be = {}
for l in open('/app/backend/.env'):
    if '=' in l:
        k, v = l.strip().split('=', 1); be[k] = v.strip('"\'')
r = requests.post(f"{base}/auth/login", json={"login": "cagandenizer88@gmail.com", "password": env["ADMIN_PASSWORD"]}, timeout=30)
print("login", r.status_code)
H = {"Authorization": "Bearer " + r.json()["access_token"]}
mdb = MongoClient(be["MONGO_URL"])[be["DB_NAME"]]
pre = mdb.products.count_documents({"deleted": {"$ne": True}})
pre_cat = mdb.categories.count_documents({})
print("pre non-deleted products", pre, "cats", pre_cat)
job_id = None
try:
    with open('/tmp/test_20500.xlsx', 'rb') as f:
        r = requests.post(f"{base}/admin/import", headers=H, files={"file": ("test_20500.xlsx", f)}, data={"gen_images": "0"}, timeout=120)
    print("import", r.status_code, r.json())
    job_id = r.json()["id"]
    t0 = time.time()
    while time.time() - t0 < 200:
        j = requests.get(f"{base}/admin/import/{job_id}", headers=H, timeout=30).json()
        if j["status"] == "done": break
        time.sleep(3)
    print("job", j["status"], j["total"], j["processed"], j.get("counts"), round(time.time() - t0, 1), "s")
    t = time.time(); r = requests.get(f"{base}/admin/products", headers=H, timeout=120)
    print("admin/products", r.status_code, len(r.json()), round(time.time() - t, 2), "s", len(r.content) // 1024, "KB")
    time.sleep(6)
    t = time.time(); r = requests.get(f"{base}/products", timeout=120)
    print("products (cold)", r.status_code, len(r.json()), round(time.time() - t, 2), "s")
    t = time.time(); r = requests.get(f"{base}/products", timeout=120)
    print("products (cached)", r.status_code, len(r.json()), round(time.time() - t, 2), "s")
finally:
    d = mdb.products.delete_many({"name": {"$regex": "^Big "}})
    cats = list(mdb.categories.find({"name": "Big"}, {"id": 1}))
    cid = [c["id"] for c in cats]
    d2 = mdb.products.delete_many({"category_id": {"$in": cid}}) if cid else None
    dc = mdb.categories.delete_many({"name": "Big"})
    dj = mdb.import_jobs.delete_one({"id": job_id}) if job_id else None
    print("cleanup: products", d.deleted_count, "by-cat", d2.deleted_count if d2 else 0, "cats", dc.deleted_count, "job", dj.deleted_count if dj else 0)
    print("post non-deleted products", mdb.products.count_documents({"deleted": {"$ne": True}}), "total products", mdb.products.count_documents({}), "cats", mdb.categories.count_documents({}))
