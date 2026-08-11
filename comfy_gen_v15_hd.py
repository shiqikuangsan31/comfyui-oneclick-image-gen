import json, sys, time, random, urllib.request, urllib.parse, os

HOST = "http://127.0.0.1:8188"
OUT_DIR = r"C:\Users\han\comfy_outputs"
CKPT = "CyberRealistic Pony [v13.0-v15.0]_v15.0 (fp32).safetensors"
UPSCALER = "4x_NMKD-Siax_200k.pth"
os.makedirs(OUT_DIR, exist_ok=True)

# Bypass system proxy for localhost
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
urllib.request.install_opener(opener)

prompt_text = sys.argv[1] if len(sys.argv) > 1 else "1girl, long flowing hair, blue eyes, gentle smile, white dress, standing in a flower garden, soft sunlight, golden hour"
prefix = sys.argv[2] if len(sys.argv) > 2 else "v15_hd"

pos = f"score_9, score_8_up, score_7_up, realistic, photorealistic, {prompt_text}, highly detailed, masterpiece, best quality, sharp focus, 8k uhd, high resolution, professional photography"
neg = ("score_6, score_5, score_4, worst quality, low quality, cartoon, anime, 3d render, cgi, "
       "plastic skin, smooth skin, waxy skin, airbrushed, doll, fake, artificial, "
       "blurry, deformed, bad anatomy, extra limbs, missing fingers, fused fingers, "
       "watermark, text, signature, letters, words, caption, nsfw, nude")

seed_base = random.randint(1, 2**31)
seed_refine = random.randint(1, 2**31)
noise_seed = random.randint(1, 2**31)

wf = {
    # 1: Load model
    "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CKPT}},
    # 2: CLIP Skip -2 (required for Pony models)
    "2": {"class_type": "CLIPSetLastLayer", "inputs": {"clip": ["1", 1], "stop_at_clip_layer": -2}},
    # 3: Positive prompt
    "3": {"class_type": "CLIPTextEncode", "inputs": {"text": pos, "clip": ["2", 0]}},
    # 4: Negative prompt
    "4": {"class_type": "CLIPTextEncode", "inputs": {"text": neg, "clip": ["2", 0]}},
    # 5: Base latent (optimal size for SDXL)
    "5": {"class_type": "EmptyLatentImage", "inputs": {"width": 1152, "height": 896, "batch_size": 1}},
    # 6: Select sampler
    "6": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "dpmpp_3m_sde"}},
    # 7: Detail Daemon wrapper (enhances skin texture, reduces plastic look)
    "7": {"class_type": "DetailDaemonSamplerNode", "inputs": {
        "sampler": ["6", 0],
        "detail_amount": 0.35,
        "start": 0.1, "end": 0.88,
        "bias": 0.55, "exponent": 1.0,
        "start_offset": 0.0, "end_offset": 0.0,
        "fade": 0.0, "smooth": False,
        "cfg_scale_override": 0
    }},
    # 8: Scheduler (exponential for best SDXL results)
    "8": {"class_type": "ExponentialScheduler", "inputs": {
        "steps": 35, "sigma_max": 14.61464, "sigma_min": 0.02916
    }},
    # 9: Base sampler (with Detail Daemon)
    "9": {"class_type": "SamplerCustom", "inputs": {
        "model": ["1", 0],
        "add_noise": True,
        "noise_seed": noise_seed,
        "cfg": 6.0,
        "positive": ["3", 0],
        "negative": ["4", 0],
        "sampler": ["7", 0],
        "sigmas": ["8", 0],
        "latent_image": ["5", 0]
    }},
    # 10: Latent upscale 1.5x
    "10": {"class_type": "LatentUpscaleBy", "inputs": {
        "samples": ["9", 0],
        "scale_by": 1.5,
        "upscale_method": "bislerp"
    }},
    # 11: Hi-res refine (regular KSampler, denoise 0.4)
    "11": {"class_type": "KSampler", "inputs": {
        "seed": seed_refine,
        "steps": 20,
        "cfg": 6.0,
        "sampler_name": "dpmpp_3m_sde",
        "scheduler": "exponential",
        "denoise": 0.4,
        "model": ["1", 0],
        "positive": ["3", 0],
        "negative": ["4", 0],
        "latent_image": ["10", 0]
    }},
    # 12: VAE Decode
    "12": {"class_type": "VAEDecode", "inputs": {
        "samples": ["11", 0],
        "vae": ["1", 2]
    }},
    # 13: Load upscaler
    "13": {"class_type": "UpscaleModelLoader", "inputs": {
        "model_name": UPSCALER
    }},
    # 14: 4x pixel-space upscale
    "14": {"class_type": "ImageUpscaleWithModel", "inputs": {
        "upscale_model": ["13", 0],
        "image": ["12", 0]
    }},
    # 15: Save image
    "15": {"class_type": "SaveImage", "inputs": {
        "filename_prefix": prefix,
        "images": ["14", 0]
    }},
}

print(f"V15-HD submitted | seed_base={seed_base} seed_refine={seed_refine} | "
      f"base=1152x896 → 1.5x latent → refine → 4x upscale | Detail Daemon ON", flush=True)

payload = json.dumps({"prompt": wf, "client_id": "hermes_v15_hd"}).encode()
req = urllib.request.Request(HOST + "/prompt", data=payload,
                              headers={"Content-Type": "application/json"})
try:
    resp = json.load(urllib.request.urlopen(req, timeout=30))
except urllib.error.HTTPError as e:
    print("SUBMIT_ERROR:", e.code, e.read().decode()[:800])
    sys.exit(1)

pid = resp["prompt_id"]
print(f"prompt_id={pid}", flush=True)

# Poll for result (up to 600s for this complex workflow)
deadline = time.time() + 600
img = None
while time.time() < deadline:
    time.sleep(3)
    try:
        h = json.load(urllib.request.urlopen(HOST + "/history/" + pid, timeout=15))
    except:
        continue
    if pid in h:
        st = h[pid].get("status", {})
        status_str = st.get("status_str", "")
        completed = st.get("completed", False)
        if status_str == "error":
            print("ERROR:", json.dumps(st)[:1200])
            sys.exit(1)
        outs = h[pid].get("outputs", {})
        for node_id, out in outs.items():
            if "images" in out and out["images"]:
                img = out["images"][0]
                break
        if img:
            break

if not img:
    print("TIMEOUT after 600s")
    sys.exit(1)

# Download result
params = urllib.parse.urlencode({
    "filename": img["filename"],
    "subfolder": img.get("subfolder", ""),
    "type": img.get("type", "output")
})
data = urllib.request.urlopen(HOST + "/view?" + params, timeout=180).read()
local = os.path.join(OUT_DIR, img["filename"])
with open(local, "wb") as f:
    f.write(data)
print(f"SAVED: {local} | bytes: {len(data)} | seed_base={seed_base}", flush=True)
