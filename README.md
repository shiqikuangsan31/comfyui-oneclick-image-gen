# ComfyUI One-Click Image Generation

本地 ComfyUI 一键出图脚本（CLI 直接生成，无需打开 ComfyUI 界面）。

## 用法

```bash
# 动漫风（Pony V6 SDXL）
python comfy_gen_v6.py "1girl, long white hair, blue eyes, white dress, flower garden" "prefix"

# 写实风（SDXL base）
python comfy_gen_v15.py "a woman in kimono at sunset" "prefix"

# 通用模型
python comfy_gen_model.py "sd_xl_base_1.0.safetensors" "prompt" "prefix"

# 宽幅（16:9 双人立绘）
python comfy_gen_v6.py "prompt" "prefix" 1216 672
```

## 特性

- 自动加 score 标签（Pony 系：`score_9, score_8_up, source_anime`）+ 负面词
- 随机 seed + 保存到 `comfy_outputs/`
- 支持宽幅（W/H 参数）——用于 H3 视频首帧立绘（16:9）
- 直接调本地 ComfyUI API（127.0.0.1:8188），无 Web UI 依赖

## 脚本

| 文件 | 用途 |
|---|---|
| `comfy_gen_v6.py` | Pony V6 动漫风（score 标签 + 宽幅支持） |
| `comfy_gen_v15.py` | 写实风（SDXL base） |
| `comfy_gen_v15_hd.py` | 写实高清版 |
| `comfy_gen_model.py` | 通用模型版（参数指定 ckpt） |
| `comfy_gen.py` | 基础版 |

## 前置

- ComfyUI 运行在 127.0.0.1:8188
- 对应 checkpoint 在 `models/checkpoints/`（Pony V6 / SDXL base）

## 许可证

Apache-2.0
