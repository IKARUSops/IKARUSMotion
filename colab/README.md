# Google Colab L4 GPU Studio Guide (1,000 CCUs/mo)

> Your **Google AI Ultra (5x)** subscription includes **1,000 Colab compute units/month** (confirmed available in Bangladesh) with **up to 24h continuous background execution**, Ubuntu 24.04, Python 3.13, built-in Antigravity CLI, and `google-colab-cli`. Use **L4 (`24 GB` VRAM, Ada Lovelace RT cores)** as the studio default so you never have to wait for the RTX 3060 12GB PC.

## 1. Monthly Compute Budget (Watch `Runtime -> View resources`)
*Unused CCUs expire after **90 days**. Burn rates fluctuate dynamically; check live usage inside Colab.*
- **L4 (`24 GB` VRAM, ~53 GiB RAM) [RECOMMENDED]:** `~1.5-2.0 CU/hr` -> **`~500-660 hrs/mo`**
- **T4 (`16 GB` VRAM):** `~1.1-1.8 CU/hr` -> `~550-900 hrs/mo`
- **A100 (`40/80 GB` VRAM):** `~5.3-8.9 CU/hr` -> `~110-185 hrs/mo` *(no RT cores; use `CUDA`, not `OPTIX`, for Blender)*

## 2. Strict ToS Rules (Keep Your Account Safe)
- **ALLOWED:** Commercial batch inference, TTS voice generation, WhisperX transcription, matting, depth maps, and headless Blender frame renders saved straight to Google Drive.
- **BANNED:** 24/7 live web servers, customer-facing APIs/webhooks, persistent tunnels (`ngrok`, Cloudflare Tunnel), and crypto mining. Always disconnect when a batch finishes.

## 3. Mount 20 TB Google Drive First (Zero Lost Renders)
```python
from google.colab import drive
drive.mount('/content/drive')
# Working root: /content/drive/MyDrive/IKARUS_Clients/<slug>/02_Working/
```

## 4. All 8 Studio GPU Workloads Ready on Colab L4
| Workload | License | VRAM | Notes |
| --- | --- | --- | --- |
| **Qwen3-TTS 1.7B** | Apache-2.0 | ~5-7 GB | Native `flash_attn` works on L4 (Ada Lovelace) |
| **Orpheus 3B `Q8_0` GGUF** | Apache-2.0 | ~4-5 GB | Colab defaults to Python 3.13; use `uv`/`micromamba` Python 3.10-3.11 for `Orpheus-FastAPI` or run `llama-cpp-python` directly |
| **IndexTTS-2.5** | Bilibili OK (<100M MAU) | ~6 GB | Pass `use_qwen_emo=True` whenever `use_emo_text=True` |
| **Dia 1.6B** | Apache-2.0 | ~4.4 GB | English `[S1]`/`[S2]` two-speaker dialogue ads |
| **WhisperX / faster-whisper `large-v3`** | BSD-2 / MIT | ~4-6 GB | ~10 hrs client audio transcribes in ~35 min (`~1.5 CU`); check pyannote license if diarizing |
| **BiRefNet / MODNet Matting** | MIT / Apache-2.0 | ~2-6 GB | Commercial-safe text-behind-head & cutout batches (never use `bria-rmbg` / RMBG 2.0/3.0) |
| **Depth Anything V2 Small** | Apache-2.0 | ~1-2 GB | Commercial-safe 2.5D parallax depth maps (never use `Large`) |
| **Blender 4.5 LTS Cycles** | GPL-3.0 app | varies | Run `blender -b scene.blend -a -- --cycles-device OPTIX` (L4 has RT cores; write frames directly to Drive) |

## 5. Run Remotely From Terminal (`google-colab-cli`)
```bash
uv tool install google-colab-cli
# Follow one-time Google sign-in, then dispatch batch jobs to L4 and pull outputs from Drive
```
