import requests

TIMEOUT = 120

def gemini_generate(api_key, model, prompt):
    if not api_key:
        raise RuntimeError("Thiếu Gemini API key.")
    model = model or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    r = requests.post(url, params={"key": api_key},
        json={"contents":[{"role":"user","parts":[{"text":prompt}]}],
              "generationConfig":{"temperature":0.7}}, timeout=TIMEOUT)
    if not r.ok:
        raise RuntimeError(f"Gemini API {r.status_code}: {r.text[:1200]}")
    data=r.json()
    try:
        return "".join(p.get("text","") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError,IndexError,TypeError):
        raise RuntimeError("Gemini trả về dữ liệu không đúng định dạng: "+str(data)[:800])

def muse_openai_compatible(api_key, base_url, model, prompt):
    if not api_key:
        raise RuntimeError("Thiếu Muse API key.")
    if not base_url:
        raise RuntimeError("Muse API cần Base URL do nhà cung cấp cung cấp.")
    url=base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/chat/completions"
    headers={"Authorization":f"Bearer {api_key}","Content-Type":"application/json"}
    payload={"model":model or "default","messages":[{"role":"user","content":prompt}],"temperature":0.7}
    r=requests.post(url,headers=headers,json=payload,timeout=TIMEOUT)
    if not r.ok:
        raise RuntimeError(f"Muse API {r.status_code}: {r.text[:1200]}")
    data=r.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError,IndexError,TypeError):
        raise RuntimeError("Muse endpoint không trả về định dạng Chat Completions: "+str(data)[:800])

def call_account(account, api_key, prompt):
    if account["mode"] != "API":
        raise RuntimeError("Tài khoản Web không gọi qua API. Hãy mở phiên Web và thao tác trực tiếp.")
    if account["provider"] == "Gemini":
        return gemini_generate(api_key,account.get("model"),prompt)
    return muse_openai_compatible(api_key,account.get("base_url"),account.get("model"),prompt)
