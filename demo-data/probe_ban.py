import requests
B="http://localhost/api"
def login(u): return requests.post(B+"/auth/login", json={"username":u,"password":"123456"},timeout=15).json()["data"]["token"]
# 禁用账号（banned1 id=15）能否登录/继续操作
r=requests.post(B+"/auth/login", json={"username":"banned1","password":"123456"},timeout=15)
print("banned1 登录 ->", r.status_code, r.json().get("message"))
t=r.json().get("data",{}).get("token") if r.json().get("data") else None
if t:
    r2=requests.get(B+"/claims/my", headers={"Authorization":"Bearer "+t}, timeout=15)
    print("banned1 用 token 调接口 ->", r2.status_code, r2.text[:80])
