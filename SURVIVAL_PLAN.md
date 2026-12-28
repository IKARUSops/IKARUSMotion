# Survival Plan: \$20+ Before February 1, 2027 (\$0 Upfront, From Bangladesh)

**Mission:** Generate at least **\$20 USD** (stretch target: **\$100+ USD** to cover March–May) cleared before **February 1, 2027**, starting **December 27, 2026** (35 days), with **\$0 upfront investment** and full compatibility with **Bangladesh payment/platform constraints**.

---

## 1. What We Explicitly Avoid (Zero Waste)

| Trap | Why We Skip It |
|---|---|
| **Stripe / PayPal** | Not natively available in Bangladesh. Don't burn days on checkout hacks. |
| **Upwork** | Requires buying Connects upfront to submit proposals (violates \$0 budget). |
| **YouTube / TikTok Ad-Share** | Monetization thresholds + 30–60 day payout lag cannot pay February's bill. Use social posting strictly as a free portfolio & lead magnet. |
| **`NVlabs/nanolize` Slurm Harness** | Costs \$358–\$14,660 in LLM tokens and 4–80 CUDA GPUs per film. We use **only** the free standalone `nano-code2video` and `nano-coding` principles. |
| **Bloodshot Mac-only 3D features** | Sparse GPU liquid, MetalRT sphere clouds, `MatExt`, `Medium3D`, and Metal OIDN are macOS-only; we keep them off the critical path. |

---

## 2. Verified Environment Note: Bloodshot CLI on Ubuntu 24.04

We installed `bloodshot v0.1.1` to `~/.local/bin/bloodshot` and verified with `ldd` that the prebuilt Linux x86_64 binary dynamically links against **FFmpeg 8** shared libraries (`libavcodec.so.62`, `libavformat.so.62`, `libavutil.so.60`, `libswscale.so.9`) plus `libexif.so.12`, which are not included in stock Ubuntu 24.04 apt (FFmpeg `6.1.1`).

- **Where Bloodshot CLI runs cleanly:** Arch Linux (current FFmpeg 8), macOS Apple Silicon (`brew install anomalyco/tap/bloodshot`), or a Linux container shipping FFmpeg 8 + `libexif`.
- **Why we aren't blocked:** Our primary 2D launch engine (`templates/saas_launch/` via Chrome + Playwright + FFmpeg 6.1 + NumPy/SciPy) and our 3D engine (`templates/blender_hero/` via Blender 4.5 LTS Cycles OptiX) run natively on Ubuntu 24.04, Linux, and Windows today with zero missing libraries.

---

## 3. Our Zero-Cost Production Stack & Hardware Split

### Software Stack (`Nanolize` + `Bloodshot` Combined)
1. **`templates/saas_launch/` (Primary 2D Fast-Cash Engine — Runs Everywhere):**
   - Built with `nano-code2video` discipline: flat files, exact `N_FRAMES = DUR * FPS` & `N_SAMPLES = DUR * SR` parity, vectorized procedural audio (`numpy` + `scipy`), and single-contact-sheet visual QA.
   - Renders crisp 16:9 (`1280x720`) and 9:16 (`720x1280`) SaaS / Dev-Tool launch teasers (kinetic type, macOS terminal typing, syntax-highlighted `CodeDiff`, rolling KPI counters, animated SVG sparklines, CTA card) from a single JSON config — generating a **custom 8-second watermarked preview for any prospect in under a minute**.
2. **`templates/blender_hero/` (High-Ticket 3D Engine — Runs on Your RTX 3060 12GB):**
   - Procedural Blender 4.5 LTS Cycles **OptiX** + OIDN + AgX 3D studio product reveal template (`scene.py` + `audio.py` + `render.sh`) parameterized via `product.json`. Turns any `.glb`/`.obj` product or brand emblem into a studio 3D commercial locally at \$0 cloud cost.
3. **`anomalyco/bloodshot` (Standalone CLI & Market Positioning):**
   - Use on Arch/FFmpeg-8/macOS when available for `qa`, `project`, `sheet`, and `track`, and leverage the fresh Dec 2026 Bloodshot release wave for open-source showcase visibility.

### Hardware Allocation
| Device | Role |
|---|---|
| **RTX 3060 12GB** | Primary 3D Cycles OptiX render node (`templates/blender_hero/`), NVENC encoding (`h264_nvenc`), and optional local voiceover/TTS/Whisper captioning at \$0 API cost. |
| **RTX 3050 4GB** | Fast parallel 2D prospect preview generator or second frame-chunk worker. |
| **This Cloud Linux VM** | Code & template hub, instant JSON-driven prospect teaser rendering, free GitHub Pages portfolio updates, and `ffprobe`/contact-sheet QA. |

---

## 4. Productized Offer Ladder (Designed to Beat \$20 Fast)

Just **1 single client** clears February's \$20 bill.

| Tier | Deliverable | Turnaround | Global Price | Local BD Price |
|---|---|---|---|---|
| **Launch Teaser** | 15–20s 720p/1080p (16:9 + 9:16), kinetic hook, terminal/UI demo, synced procedural audio | 24–48h | **\$25** | **2,500 BDT** |
| **Full Launch Film** | 24–45s (16:9 + 9:16), full feature flow, real UI captures, optional voiceover mix | 48h | **\$50** | **5,000 BDT** |
| **3D Product Hero Ad** | 12–20s Cycles OptiX 3D studio reveal (RTX 3060 12GB) + synced audio | 72h | **\$60** | **6,000 BDT** |
| **Business Website (Standalone)** | Up to 5 mobile-ready pages, WhatsApp/email capture, speed setup, client-owned hosting | 4–5 days | **\$75** | **8,500 BDT** |
| **Website + Video Launch Pack** | 1–5 page business/product site + 20s promo video (16:9 + 9:16) + search basics | 4–5 days | **\$95** | **10,500 BDT** |
| **Mini-ERP / Business Ops System** | 1 core web module replacing paper/Excel/WhatsApp (orders, stock, dues, or bookings), `$0`/user fees | 7–14 days | **\$190** | **22,000 BDT** |
| **Complete Digital Upgrade** | Up to 5-page website + 30s studio promo film + 2-module operations system + 30d support | 14–21 days | **\$290** | **32,000 BDT** |
| **System & Site Care** | Backups, uptime monitoring, security updates, up to 2h monthly tweaks | Monthly | **\$30/mo** | **3,500 BDT/mo** |
| **Monthly Content Retainer** | 4× short release/promo videos per month + ongoing page updates | Weekly | **\$120/mo** | **12,000 BDT/mo** |

**The Closing Hook:** Every prospect gets a **free preview first** (an 8-second custom video cut or a clickable 1-screen site/dashboard mockup built with *their* real business name and workflow) before paying a cent.

---

## 5. Bangladesh \$0-Upfront Sales & Payout Rails

### Track A — Fastest Cash (0–3 Day Clearing, Recommended First)
1. **Direct Global Founders (X/Twitter, Reddit `r/forhire`, `r/SideProject`, `r/indiehackers`, GitHub Trending, Product Hunt Coming Soon, Discord dev communities):**
   - **Payout rail:** **Payoneer Payment Request** (free account in BD; \$20 minimum; client pays by credit/debit card or ACH; withdraws directly to **bKash** or Bangladeshi bank, or pays your \$20 plan via Payoneer/dual-currency card). Wise / direct bank transfer / USDT also work if the client prefers.
2. **Local Bangladeshi Direct Clients (Zero Cross-Border Friction):**
   - Dhaka/Chittagong/Sylhet software houses, SaaS agencies, ed-tech creators/YouTubers, and e-commerce brands (3D product spins + launch reels).
   - **Payout rail:** Instant **bKash / Nagad / local BD bank** (2,500–3,000 BDT covers \$20 USD on any passport-endorsed dual-currency Visa/Mastercard debit card such as EBL Aqua, City, Brac, or Islami Bank).

### Track B — Free Global Marketplace (Publish This Week!)
- **Fiverr (100% Free to List from Bangladesh):**
  - Publish the ready-to-paste gig in [`outreach/fiverr_gig.md`](outreach/fiverr_gig.md) (starting at \$25).
  - **CRITICAL DEADLINE:** Fiverr holds funds for **14 days after order completion** (7 days for Seller Plus) and withdraws to Payoneer or BD bank. To have cash cleared before **Feb 1**, an order must be **completed by January 15–16**. Treat Fiverr as a parallel pipeline alongside Track A, not the sole bet.

---

## 6. Week-by-Week Execution Schedule (Dec 27 → Jan 31)

- **Week 1 (Dec 27 – Jan 2) — Launch Assets Live:**
  - [x] Build & verify `templates/saas_launch/` (16:9 + 9:16), `templates/blender_hero/`, free GitHub Pages portfolio (`docs/index.html`), and outreach kit.
  - [ ] Push `IKARUSops/IKARUSMotion` to GitHub and enable **GitHub Pages** (`Settings → Pages → main / docs`).
  - [ ] Insert your real contact email / X / Fiverr links into `docs/index.html`.
  - [ ] Publish Fiverr gig using `outreach/fiverr_gig.md` (free).
  - [ ] Render 1 Blender 3D hero demo locally on your **RTX 3060 12GB** and add it to the portfolio.
- **Week 2 (Jan 3 – Jan 9) — First 35 Personalized Previews Sent:**
  - Send **5 personalized 8-second watermarked teasers/day** to active launches (Product Hunt Coming Soon, GitHub Trending, Reddit `r/SideProject`, X `#buildinpublic`) + 2 local BD startup/e-commerce leads/day.
  - Post 2 short breakdown clips on X/Reddit/LinkedIn linking to your portfolio.
- **Week 3 (Jan 10 – Jan 16) — Close First 1–3 Paid Orders (Fiverr Cutoff Window):**
  - Follow up once (day 3) on opened DMs/emails.
  - Deliver first paid order(s) within 24–48h. **Target: \$25–\$75 booked by Jan 15.**
- **Week 4 (Jan 17 – Jan 24) — Deliver, Collect Testimonials, Pitch Retainer:**
  - Collect 1-sentence testimonial + portfolio permission from each client.
  - Pitch 1 client on a **\$120/mo changelog retainer** for February.
- **Week 5 (Jan 25 – Jan 31) — Settle Funds & Secure February Renewal:**
  - Withdraw cleared Payoneer / Fiverr / bKash balance to your card by **Jan 27** so the **\$20 February renewal** clears with zero stress.

---

## 7. Division of Labor

- **Agent handles (90%):** Editing configs, customizing scenes/scripts, rendering 16:9 & 9:16 previews and client masters, running `ffprobe`/contact-sheet QA, maintaining the portfolio site, researching live launches, and drafting tailored pitches.
- **Operator handles (10%):** Owning GitHub/X/Reddit/Fiverr/Payoneer/bKash accounts, sending outreach messages from personal accounts, approving client quotes, and collecting/withdrawing payments.
