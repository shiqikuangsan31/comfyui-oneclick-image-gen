import json, sys, time, random, urllib.request, urllib.parse, os

HOST = "http://127.0.0.1:8188"
WF_PATH = r"C:\Users\han\AppData\Local\hermes\skills\creative\comfyui\workflows\sdxl_txt2img.json"
OUT_DIR = r"C:\Users\han\comfy_outputs"
os.makedirs(OUT_DIR, exist_ok=True)

# disable any proxy for localhost calls
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
urllib.request.install_opener(opener)

wf = json.load(open(WF_PATH, encoding="utf-8"))
# strip non-node top-level keys (e.g. _comment) -> keep only dict nodes with class_type
wf = {k: v for k, v in wf.items() if isinstance(v, dict) and "class_type" in v}

prompt_text = sys.argv[1] if len(sys.argv) > 1 else "a beautiful test landscape"
neg_text = "ugly, blurry, low quality, deformed, bad anatomy, extra limbs, watermark, text, signature"
wf["6"]["inputs"]["text"] = prompt_text
wf["7"]["inputs"]["text"] = neg_text
seed = random.randint(1, 2**31)
wf["3"]["inputs"]["seed"] = seed

payload = json.dumps({"prompt": wf, "client_id": "hermes_luoli"}).encode()
req = urllib.request.Request(HOST + "/prompt", data=payload, headers={"Content-Type": "application/json"})
resp = json.load(urllib.request.urlopen(req, timeout=30))
pid = resp["prompt_id"]
print("submitted prompt_id:", pid, "seed:", seed, flush=True)

deadline = time.time() + 280
img = None
while time.time() < deadline:
    time.sleep(2)
    try:
        h = json.load(urllib.request.urlopen(HOST + "/history/" + pid, timeout=15))
    except Exception:
        continue
    if pid in h:
        outs = h[pid].get("outputs", {})
        for node_id, out in outs.items():
            if "images" in out and out["images"]:
                img = out["images"][0]
                break
        if img:
            break
        st = h[pid].get("status", {})
        if st.get("status_str") == "error":
            print("EXECUTION_ERROR:", json.dumps(st)[:800])
            sys.exit(1)
if not img:
    print("TIMEOUT waiting for image")
    sys.exit(1)

params = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""), "type": img.get("type", "output")})
data = urllib.request.urlopen(HOST + "/view?" + params, timeout=120).read()
local = os.path.join(OUT_DIR, img["filename"])
open(local, "wb").write(data)
print("SAVED:", local, "bytes:", len(data), flush=True)
