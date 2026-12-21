import requests
B="http://localhost/api"
def login(u):
    return requests.post(B+"/auth/login", json={"username":u,"password":"123456"},timeout=15).json()["data"]["token"]
u1=login("user1"); ad=login("admin")
r=requests.post(B+"/admin/items/8/remind-claims", headers={"Authorization":"Bearer "+u1}, timeout=15)
print("user1 越权 ->", r.status_code, repr(r.text[:80]))
r=requests.post(B+"/admin/items/8/remind-claims", headers={"Authorization":"Bearer "+ad}, timeout=15)
print("admin ->", r.status_code, r.json()["message"])
