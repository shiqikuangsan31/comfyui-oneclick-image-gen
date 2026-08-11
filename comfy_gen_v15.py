import json, sys, time, random, urllib.request, urllib.parse, os

HOST = "http://127.0.0.1:8188"
OUT_DIR = r"C:\Users\han\comfy_outputs"
CKPT = "CyberRealistic Pony [v13.0-v15.0]_v15.0 (fp32).safetensors"
os.makedirs(OUT_DIR, exist_ok=True)

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
urllib.request.install_opener(opener)

prompt_text = sys.argv[1] if len(sys.argv) > 1 else "1girl, long flowing hair, blue eyes, gentle smile, white dress, standing in a flower garden, butterflies, soft sunlight"
prefix = sys.argv[2] if len(sys.argv) > 2 else "v15"

pos = f"score_9, score_8_up, score_7_up, realistic, photorealistic, {prompt_text}, highly detailed, masterpiece, best quality"
neg = ("score_6, score_5, score_4, worst quality, low quality, cartoon, anime, 3d render, cgi, "
       "blurry, deformed, bad anatomy, extra limbs, watermark, text, signature, nsfw, nude")

seed = random.randint(1, 2**31)

wf = {
    "3": {"class_type": "KSampler", "inputs": {
        "seed": seed, "steps": 30, "cfg": 6.0,
        "sampler_name": "dpmpp_2m", "scheduler": "karras", "denoise": 1.0,
        "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
        "latent_image": ["5", 0]}},
    "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CKPT}},
    "5": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"text": pos, "clip": ["4", 1]}},
    "7": {"class_type": "CLIPTextEncode", "inputs": {"text": neg, "clip": ["4", 1]}},
    "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
    "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": prefix, "images": ["8", 0]}},
}

payload = json.dumps({"prompt": wf, "client_id": "hermes_v15"}).encode()
req = urllib.request.Request(HOST + "/prompt", data=payload, headers={"Content-Type": "application/json"})
try:
    resp = json.load(urllib.request.urlopen(req, timeout=30))
except urllib.error.HTTPError as e:
    print("SUBMIT_ERROR:", e.code, e.read().decode()[:800])
    sys.exit(1)
pid = resp["prompt_id"]
print(f"V15 submitted | prompt_id={pid} | seed={seed}", flush=True)

deadline = time.time() + 300
img = None
while time.time() < deadline:
    time.sleep(2)
    try:
        h = json.load(urllib.request.urlopen(HOST + "/history/" + pid, timeout=15))
    except:
        continue
    if pid in h:
        outs = h[pid].get("outputs", {})
        for node_id, out in outs.items():
            if "images" in out and out["images"]:
                img = out["images"][0]
                break
        if img: break
        st = h[pid].get("status", {})
        if st.get("status_str") == "error":
            print("ERROR:", json.dumps(st)[:800])
            sys.exit(1)
if not img:
    print("TIMEOUT")
    sys.exit(1)

params = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""), "type": img.get("type", "output")})
data = urllib.request.urlopen(HOST + "/view?" + params, timeout=120).read()
local = os.path.join(OUT_DIR, img["filename"])
open(local, "wb").write(data)
print("SAVED:", local, "bytes:", len(data), flush=True)