# Studio Voice Casting Memo (Commercial-Safe Voiceover Guide)

A living studio memo covering every commercial-safe local and free voiceover model, every verified voice ID, and **which voice fits which client video** so every delivery feels personal instead of generic AI.

Machine-readable source of truth: `voiceover/voice_catalog.json`  
Unified CLI runner: `python voiceover/studio_vo.py`

> Note on voice counts: Upstream `Lex-au/Orpheus-FastAPI` README states "24 voices", while its actual `tts_engine/inference.py` exports **25 voices** (8 English + 17 multilingual). All 25 are cataloged and supported here.

---

## 1. Client-to-Voice Decision Matrix (12 Personalization Presets)

Use `--cast <id>` with `studio_vo.py` to apply the matched voice and mix settings automatically.

| Preset ID | Client / Video Type | Primary Pick | Backup Pick | Duck / Music | Why It Fits That Buyer |
| --- | --- | --- | --- | --- | --- |
| `saas_founder_launch` | SaaS, dev tools, flagship studio demo | `qwen3:Ryan` | `orpheus:dan` | `-8.5 dB` / `0.78` | Strong rhythmic drive with per-act emotional `instruct` prompts |
| `saas_modern_female` | Design tools, fintech, productivity SaaS | `orpheus:tara` | `qwen3-design:founder_crisp_female` | `-8.5 dB` / `0.76` | Top-ranked Orpheus conversational realism with natural pauses |
| `bd_smb_bangla` | Dhaka shops, clinics, restaurants, real estate (Bangla) | `human_adobe:phone_bn` | `human_adobe:phone_en` | `-9.0 dB` / `0.72` | 100% authentic commercial Bangla with zero AI tell or license risk |
| `bd_smb_english` | BD export houses, agencies, English SMB demos | `qwen3-design:south_asian_english` | `qwen3:Aiden` | `-8.5 dB` / `0.78` | Relatable, clear South Asian founder tone built for global trust |
| `luxury_3d_hardware` | Watches, perfumes, audio gear, Blender 3D hero | `qwen3-design:deep_trailer_male` | `orpheus:leo` | `-9.5 dB` / `0.80` | Low baritone control that lets bass hits and 3D lighting breathe |
| `b2b_enterprise_erp` | Mini-ERP, wholesale, manufacturing, logistics | `qwen3-design:calm_b2b_advisor` | `orpheus:mia` | `-9.0 dB` / `0.72` | Calm executive phrasing around pricing and zero per-user fees |
| `energetic_social_reel` | 9:16 Reels, Shorts, TikTok, DTC drops | `orpheus:jess` | `qwen3-design:energetic_social_female` | `-8.0 dB` / `0.80` | Youthful upbeat hook designed to hold the first 3 seconds |
| `calm_wellness_edtech` | Clinics, courses, wellness, nonprofits | `orpheus:leah` | `qwen3-design:friendly_storyteller` | `-9.5 dB` / `0.70` | Gentle comfort; quieter music bed keeps soft consonants clear |
| `podcast_dialogue_ad` | Two-speaker problem/solution ads, X clips | `dia:customer_vs_founder` | `dia:two_host_podcast_demo` | `-9.0 dB` / `0.68` | One-pass `[S1]`/`[S2]` banter with organic laughs and sighs |
| `exact_timing_dub` | Tight 15s ad slots, localized client dubs | `indextts25:warm_founder` | `qwen3:Ryan` | `-8.5 dB` / `0.76` | Exact `duration_factor` (`0.5x-2.0x`) + 8-axis `emo_vector` |
| `fast_laptop_4gb_draft` | Rapid timing drafts on RTX 3050 4GB / CPU | `kokoro:af_heart` | `kokoro:bf_emma` | `-8.5 dB` / `0.76` | Instant local render; lock timing before running final GPU voice |
| `multilingual_global` | FR, DE, ES, IT, KO, HI, ZH client campaigns | `orpheus:sergio` | `qwen3:Sohee` | `-8.5 dB` / `0.76` | Swap language-specific GGUF pack for native prosody |

---

## 2. Model-by-Model Voice Roster & Output Notes

### A. Qwen3-TTS 1.7B (`Apache 2.0`, ~3.4 GB VRAM bf16 on RTX 3060 12GB)
Best all-round choice for commercial emotional narration, custom designed voices, and 3-second Base cloning across 10 languages (`en`, `zh`, `ja`, `ko`, `de`, `fr`, `ru`, `pt`, `es`, `it`). Always spell out numbers and prices in words (`twenty-five dollars`).

**All 9 Built-in `CustomVoice` Speakers:**

| Speaker | Gender | Native | Timbre | Best For | Avoid For |
| --- | --- | --- | --- | --- | --- |
| `Ryan` | Male | EN | Dynamic, strong rhythmic drive | SaaS launches, product demos, upbeat tech promos | Quiet luxury or gentle medical ads |
| `Aiden` | Male | EN | Sunny American, clear midrange | Friendly SMB explainers, onboarding, local promos | Dark cinematic 3D hardware trailers |
| `Vivian` | Female | ZH | Bright, slightly edgy young | Mandarin social launches, bold creator apps | Formal English ERP demos |
| `Serena` | Female | ZH | Warm, gentle young | Wellness, skincare, edtech, Mandarin brand stories | Loud discount countdowns |
| `Uncle_Fu` | Male | ZH | Seasoned low mellow | Heritage brands, executive trust, Mandarin storytelling | Fast TikTok hooks |
| `Dylan` | Male | ZH (Beijing) | Youthful clear natural | Mandarin tech tutorials, dev demos | English-only flagship launches |
| `Eric` | Male | ZH (Sichuan) | Lively slightly husky | Regional food/lifestyle reels, witty hooks | Formal B2B finance |
| `Ono_Anna` | Female | JA | Playful light nimble | Japanese mobile apps, indie games, tutorials | Heavy industrial 3D reveals |
| `Sohee` | Female | KO | Warm rich emotion | K-beauty, lifestyle commerce, Korean brand films | Fast English CLI promos |

**8 Custom `VoiceDesign -> Base` Persona Presets (`--model qwen3-design`):**
- `founder_warm_male`: Neutral warm late-20s founder (SaaS launches, agency intros).
- `founder_crisp_female`: Confident early-30s North American founder (fintech, design SaaS).
- `luxury_british_female`: Poised British RP narrator (3D reveals, watches, high-ticket agencies).
- `deep_trailer_male`: Controlled dark baritone (Blender 3D hardware, AI trailers).
- `south_asian_english`: Clear Dhaka-global English founder (BD SMBs selling globally, IT consultancies).
- `energetic_social_female`: Bright mid-20s creator energy (9:16 Reels, Shorts, ecommerce).
- `calm_b2b_advisor`: Measured early-40s advisor (Mini-ERP, clinics, logistics, manufacturing).
- `friendly_storyteller`: Empathetic 30s female storyteller (edtech, case studies, community brands).

---

### B. Orpheus TTS 3B `Q8_0` GGUF (`Apache 2.0`, ~8 GB VRAM runtime on RTX 3060 12GB)
Best for casual English realism and inline emotive reactions. Run via LM Studio / `llama.cpp` + `Lex-au/Orpheus-FastAPI` (note: Orpheus-FastAPI requires **Python 3.8 to 3.11** or Docker, not 3.12). Use **`Q8_0`** instead of 4-bit to preserve emotional range; start at `temperature=0.6` and `repetition_penalty=1.1`.

**8 Supported Emotive Tags:** `<laugh>`, `<chuckle>`, `<sigh>`, `<cough>`, `<sniffle>`, `<groan>`, `<yawn>`, `<gasp>`. Unsupported tags get spoken aloud or add noise.

**All 8 English Voices (official Canopy Labs realism order):**

| Rank | Voice | Gender | Timbre | Best For |
| --- | --- | --- | --- | --- |
| 1 | `tara` | Female | Conversational, clear | Default English ad, SaaS demos, warm social hooks |
| 2 | `leah` | Female | Warm, gentle | Healthcare, wellness, family businesses |
| 3 | `jess` | Female | Energetic, youthful | 9:16 social reels, consumer apps, ecommerce |
| 4 | `leo` | Male | Authoritative, deep | 3D hardware reveals, B2B ERP trust videos |
| 5 | `dan` | Male | Friendly, casual | Founder-style demos, dev tools, tutorials |
| 6 | `mia` | Female | Professional, articulate | Corporate tours, pricing walkthroughs, consulting |
| 7 | `zac` | Male | Enthusiastic, dynamic | Launch announcements, discount promos |
| 8 | `zoe` | Female | Calm, soothing | Meditation, luxury skincare, slow 3D showcases |

**All 17 Multilingual Voices (swap matching language GGUF in LM Studio):**
- French (`Orpheus-3b-French-FT-Q8_0.gguf`): `pierre` (M, sophisticated), `amelie` (F, elegant), `marie` (F, spirited)
- German (`Orpheus-3b-German-FT-Q8_0.gguf`): `jana` (F, clear), `thomas` (M, authoritative), `max` (M, energetic)
- Spanish (`Orpheus-3b-Italian_Spanish-FT-Q8_0.gguf`): `javi` (M, warm), `sergio` (M, professional), `maria` (F, friendly)
- Italian (`Orpheus-3b-Italian_Spanish-FT-Q8_0.gguf`): `pietro` (M, passionate), `giulia` (F, expressive), `carlo` (M, refined)
- Korean (`Orpheus-3b-Korean-FT-Q8_0.gguf`): `유나` (F, melodic), `준서` (M, confident)
- Hindi (`Orpheus-3b-Hindi-FT-Q8_0.gguf`): `ऋतिका` (F, expressive)
- Mandarin (`Orpheus-3b-Chinese-FT-Q8_0.gguf`): `长乐` (F, gentle), `白芷` (F, clear)

---

### C. Kokoro-82M v1.0 (`Apache 2.0`, <1 GB VRAM, fast on RTX 3050 4GB & CPU)
Flatter emotion than Qwen3/Orpheus/IndexTTS, so use it primarily for **instant laptop draft timing checks**, neutral tutorials, British/Hindi alternates, and custom **weighted blends**. Punctuation drives rhythm; SSML/emotion tags are ignored.

**Measured Acoustic Traps (verified Aug 2026 measurements):**
- Do not trust circulating adjectives blindly: `am_fenrir` ("deep") actually measures **134 Hz** (3rd-highest male), whereas `am_onyx` measures **83 Hz** (lowest true bass in the entire set).
- `bf_emma` is the brightest English voice (`2154 Hz` spectral centroid, `178 Hz` F0); `am_echo` is the darkest (`909 Hz` centroid, `106 Hz` F0); `bm_daniel` has the least pitch movement (`120 Hz` F0).
- Identical text varies up to **77% in clip length** between the fastest and slowest voices (`12.8s` to `22.6s`).
- The `speed` argument saturates near **`2.2x`** (requesting `6.0x` delivers only `2.72x`).

**Curated Commercial Voice Blends (`studio_vo.py` supports `+`, `(weight)`, and `,`):**
- `af_heart(0.6)+af_bella(0.4)`: Warm + bright US female SaaS narrator.
- `bf_emma(0.7)+af_heart(0.3)`: Modern British-leaning premium explainer.
- `am_michael(0.7)+am_onyx(0.3)`: Deeper grounded US male B2B/ERP voice.
- `am_puck(0.6)+am_michael(0.4)`: Clean energetic dev-tool walkthrough.

**All 54 Official Voices & `VOICES.md` Grades:**
- **US English (`a`, 20):** `af_heart` (A, 193 Hz, warm default), `af_bella` (A-, 203 Hz, bright top female), `af_nicole` (B-, breathy/ASMR), `af_aoede` (C+), `af_kore` (C+), `af_sarah` (C+), `af_alloy` (C), `af_nova` (C, crisp product VO), `af_sky` (C-, 149 Hz calm), `af_jessica` (D), `af_river` (D), `am_fenrir` (C+, 134 Hz), `am_michael` (C+, best solo US male), `am_puck` (C+, playful), `am_echo` (D, 106 Hz darkest), `am_eric` (D, 151 Hz highest male), `am_liam` (D), `am_onyx` (D, 83 Hz lowest bass), `am_santa` (D-), `am_adam` (F+, skip for client work).
- **British English (`b`, 8):** `bf_emma` (B-, 178 Hz brightest), `bf_isabella` (C), `bf_alice` (D, 201 Hz most pitch movement), `bf_lily` (D), `bm_george` (C, classic narrator), `bm_fable` (C, storybook), `bm_lewis` (D+), `bm_daniel` (D, 120 Hz flattest).
- **Japanese (`j`, 5, CC BY):** `jf_alpha` (C+), `jf_gongitsune` (C), `jf_tebukuro` (C), `jf_nezumi` (C-), `jm_kumo` (C-).
- **Mandarin (`z`, 8):** `zf_xiaobei`, `zf_xiaoni`, `zf_xiaoxiao`, `zf_xiaoyi`, `zm_yunjian`, `zm_yunxi`, `zm_yunxia`, `zm_yunyang` (all D; prefer Qwen3 for final Mandarin).
- **Spanish (`e`, 3, ungraded):** `ef_dora`, `em_alex`, `em_santa`.
- **French (`f`, 1, CC BY):** `ff_siwis` (B-).
- **Hindi (`h`, 4):** `hf_alpha` (C), `hf_beta` (C), `hm_omega` (C), `hm_psi` (C).
- **Italian (`i`, 2):** `if_sara` (C), `im_nicola` (C).
- **Brazilian Portuguese (`p`, 3, ungraded):** `pf_dora`, `pm_alex`, `pm_santa`.

---

### D. IndexTTS-2.5 (bilibili Model Use License Agreement, ~6 GB VRAM bf16 on RTX 3060 12GB)
**Commercial license check:** Permitted for commercial client videos as long as you (and affiliates) stay below **100M monthly active users** and **RMB 1 billion annual revenue**. Do not use outputs to train competing AI models.
- Zero-shot cloning across `EN`, `ZH`, `JA`, `ES`, `AR` with **speaker/emotion decoupling**.
- **`duration_factor` (`0.5x` to `2.0x`)** lets you lock speech into tight video slots (stay around `0.85` to `1.15` for natural pacing).
- **8-axis `emo_vector`** order: `[happy, angry, sad, afraid, disgusted, melancholic, surprised, calm]`. Built-in CLI presets:
  - `warm_founder`: `[0.35, 0, 0, 0, 0, 0, 0.05, 0.6]`
  - `excited_launch`: `[0.75, 0, 0, 0, 0, 0, 0.25, 0]`
  - `calm_enterprise`: `[0.1, 0, 0, 0, 0, 0, 0, 0.9]`
  - `empathetic_problem`: `[0, 0, 0.25, 0, 0, 0.25, 0, 0.5]`
- Gotcha: `use_emo_text=True` on IndexTTS-2.5 raises `RuntimeError` unless `IndexTTS2(..., use_qwen_emo=True)` is passed (`studio_vo.py` handles this automatically).

---

### E. Nari Labs Dia 1.6B (`Apache 2.0`, ~4.4 GB VRAM bf16 on RTX 3060 12GB)
English-only two-speaker dialogue specialist (`nari-labs/Dia-1.6B-0626`). No CPU fallback in 1.6B.
- Format lines with `[S1]` and `[S2]` and end with the second-to-last speaker tag for cleaner endings.
- Nonverbal cues in parentheses: `(laughs)`, `(sighs)`, `(chuckles)`, `(clears throat)`.
- Built-in templates in `voice_catalog.json`: `customer_vs_founder` and `two_host_podcast_demo`.

---

### F. Human Phone Read + Adobe Podcast Enhance Speech v2 (Free, 100% Owned)
The #1 choice for **commercial Bangla** and authentic founder intros. Record 15 cm from a smartphone mic with soft fabric behind you (1-second pause between lines), clean in Adobe Podcast Enhance (free, up to 30 min/file), and run `apply_vo.py --no-polish`.

---

## 3. 60-Second Client Personalization Workflow

1. **Match the buyer:** Check the table above (`python voiceover/studio_vo.py --list-casts`).
2. **Audition 2 or 3 finalists on the client's real hook line:**
   ```powershell
   python voiceover/studio_vo.py --audition "Your clinic loses appointments every time calls go unanswered." --voices "qwen3:Ryan,orpheus:leah,kokoro:bf_emma" --out-dir voiceover/out
   ```
3. **Render the winning voice + sidechain ducking onto the video:**
   ```powershell
   python voiceover/studio_vo.py --cast saas_founder_launch --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/client_vo.mp4
   ```
4. **Tune the mix without regenerating speech:** Pass `--duck-db -10 --music-gain 0.72` to `apply_vo.py`.
5. **Save the winner per client:** Record the chosen `model:voice` + `duck_db` in that client's brief so follow-up reels sound like the same brand.

---

## 4. Commercial Red List (Never Ship on Paid Client Work)

| Model / Tier | Reason to Exclude |
| --- | --- |
| `ehzawad/orpheus-bangla-emotional-tts` | Research-Only Non-Commercial License 1.0 (requires written permission) |
| ElevenLabs Free Tier | No commercial license and requires credit attribution |
| F5-TTS pretrained weights | Code is MIT, but Emilia pretrained weights are CC-BY-NC-4.0 |
| Coqui XTTS-v2 | Non-commercial CPML license |
| Fish Audio S2-Pro / Higgs TTS 3 | Non-commercial / research-only weights + heavy VRAM |
| Chatterbox | Retired Aug 2026 + embeds Resemble Perth audio watermarks |
