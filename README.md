# 🎙️ Hearly — AI Voice Isolation & Meeting Transcription

<p align="center">
  <b>Isolate your voice. Suppress background noise & other speakers. Transcribe meetings in real-time.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Manifest-V3-blue?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Manifest V3" />
  <img src="https://img.shields.io/badge/React-18.x-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 18" />
  <img src="https://img.shields.io/badge/TypeScript-5.x-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/ONNX_Runtime-Web-005CED?style=for-the-badge&logo=onnx&logoColor=white" alt="ONNX Runtime Web" />
  <img src="https://img.shields.io/badge/SpeechBrain-ECAPA--TDNN-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white" alt="SpeechBrain ECAPA-TDNN" />
  <img src="https://img.shields.io/badge/Hugging_Face-Model_Hub-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black" alt="Hugging Face" />
</p>

---

## 📖 Overview

**Hearly** is an AI-powered voice isolation and real-time meeting assistant Chrome extension. It creates a personalized voice profile using a brief enrollment process and leverages a low-latency WebAudio AudioWorklet and a high-precision **SpeechBrain ECAPA-TDNN ONNX model** to dynamically isolate your voice while suppressing background chatter, ambient noise, and other meeting participants in real time.

Compatible with **Google Meet**, **Zoom**, and **Microsoft Teams**, Hearly patches your microphone stream live in-browser and provides tiered offline/cloud transcription with encrypted local storage.

---

## ✨ Key Features

- 🎯 **AI Voice Enrollment & Isolation**: Enrolls your voice profile (192-dimensional ECAPA-TDNN centroid vector) in under 30 seconds and suppresses non-matching speaker audio via dynamic AudioWorklet gain gating.
- 🌐 **Seamless Meeting Integration**: Instant, non-intrusive integration into Google Meet, Zoom, and MS Teams using dedicated content scripts and in-meeting overlays.
- ⚡ **Real-Time AudioWorklet Processing**: Zero-latency, browser-native audio stream filtering running directly on the WebAudio thread.
- 🧠 **SpeechBrain ECAPA-TDNN ONNX Engine**: Powered by a full 83.4 MB pretrained ECAPA-TDNN model hosted on Hugging Face Hub, achieving a proven **0.3822 separation margin** on real human speech benchmarks.
- 📝 **Live Subtitles & Tiered Transcription**:
  - **Cloud STT**: Near-instant transcription via Groq Cloud (`whisper-large-v3-turbo`).
  - **Local Offline STT**: Browser-native quantized Whisper Tiny ONNX with Transformers.js.
  - **Meeting Overlays**: Floating in-call subtitle bar with active speaker identification.
- 🔒 **End-to-End Hardened Security**: Voice profiles and meeting transcripts are encrypted using AES-GCM 256-bit with non-extractable CryptoKeys stored in IndexedDB. Plaintext fallbacks are strictly rejected.
- 📡 **Dynamic Manifest Delivery**: Dedicated Node.js microservice (`hearly-cloud-server`) delivers real-time model manifests, checksums, and versioning.

---

## 📁 Repository Structure

```
Hearly_extension/
├── hearly-extension/       # Manifest V3 Chrome Extension (React 18 + TypeScript + AudioWorklet + ONNX Runtime Web)
│   ├── src/
│   │   ├── ai/            # ECAPA-TDNN speaker model inference, STT pipelines, and profile managers
│   │   ├── audio/         # AudioWorklet processors, voice fingerprinting, and WAV encoders
│   │   ├── extension/     # Background service worker, content scripts (Meet, Zoom, Teams), and mic patch
│   │   ├── popup/         # React popup UI (Home, Enrollment, History, Settings)
│   │   ├── services/      # Hardened AES-GCM cryptoStorage, Supabase (pgvector), and cloud services
│   │   └── __tests__/     # Comprehensive Vitest test suites (31/31 passing)
│   └── public/            # Extension manifest, icons, and WASM runtime binaries
├── hearly-cloud-server/    # Minimal Node.js model delivery & manifest backend
│   ├── server.mjs         # Microservice serving /api/models/manifest with full CORS
│   └── models-manifest.json # Dynamic model URLs, hashes, and specifications
├── hearly-model/           # Python ML toolkit, ONNX exporters, and accuracy benchmarks
│   ├── export_speaker_onnx.py  # Reproducible SpeechBrain ECAPA-TDNN to ONNX exporter
│   ├── test_speaker_accuracy.py # Real human speech accuracy benchmark (same vs different speaker)
│   ├── debug_features.py       # Numerical parity test (SpeechBrain vs JS feature extraction)
│   └── test_whisper_accuracy.py # Whisper STT verification benchmark
├── docs/                   # Architectural audits, launch checklists, and documentation
├── current report of hearly # Master codebase audit and production readiness report
└── package.json            # Root workspace configuration
```

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Browser ["Chrome Extension (Manifest V3)"]
        UI["Popup App (React 18 + Tailwind)"]
        CS["Content Script (Meet / Zoom / Teams)"]
        INJ["Mic Patch (navigator.mediaDevices.getUserMedia)"]
        AW["AudioWorklet (hearly-processor.ts)"]
        SW["Background Service Worker (background.ts)"]
        CACHE["Cache API (hearly-models-v1)"]
        IDB["IndexedDB (Non-extractable AES-GCM Keys)"]
    end

    subgraph Remote ["Remote Infrastructure & Cloud"]
        HF["Hugging Face Hub (ECAPA-TDNN ONNX 83.4 MB)"]
        SERVER["Hearly Cloud Server (/api/models/manifest)"]
        GROQ["Groq Cloud API (Whisper-large-v3-turbo)"]
        SUPA["Supabase pgvector (Optional centroid sync)"]
    end

    INJ -->|Microphone Stream| AW
    AW -->|Filtered Voice Stream| CS
    AW -->|120ms Audio Windows| SW
    SW -->|Preloads & Queries| CACHE
    CACHE -.->|Downloads Model| HF
    SW -->|Validates Versions| SERVER
    SW -->|Fast Transcribe| GROQ
    UI -->|Stores Profiles / Transcripts| IDB
    UI -.->|Sync Vector Store| SUPA
```

---

## 🚀 Getting Started

### Prerequisites
- **Node.js**: `v18.x` or higher
- **npm**: `v9.x` or higher
- **Python**: `3.10+` (optional, only for running ML export & accuracy benchmarks)

---

### 1. Build and Load Chrome Extension (`hearly-extension`)

```bash
# Navigate to extension directory
cd hearly-extension

# Install dependencies
npm install

# Run automated tests (all 31 tests should pass)
npm test

# Build production bundles
npm run build
```

**Load Unpacked Extension into Chrome:**
1. Open `chrome://extensions/` in Google Chrome.
2. Enable **Developer mode** toggle in the top-right corner.
3. Click **Load unpacked** and select `hearly-extension/dist`.
4. Inspect the background service worker to confirm:
   ```
   [Hearly] ECAPA model loaded from remote (size: 83439414 bytes)
   [Hearly] ECAPA-TDNN ONNX session initialized successfully.
   ```

---

### 2. Run Cloud Manifest Server (`hearly-cloud-server`)

The manifest server delivers real-time model URLs and metadata:

```bash
cd hearly-cloud-server

# Install dependencies
npm install

# Start server (runs on port 8787)
npm start
```

Verify in your browser or terminal:
```bash
curl http://localhost:8787/api/models/manifest
```

---

### 3. ML Model Verification Benchmarks (`hearly-model`)

To verify the ECAPA-TDNN speaker verification model on real human speech:

```bash
cd hearly-model

# Create and activate virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
# source .venv/bin/activate

# Install requirements
pip install -r requirements.txt

# Run feature extraction numerical parity test (SpeechBrain vs JS)
python debug_features.py

# Run speaker verification accuracy benchmark
python test_speaker_accuracy.py
```

**Benchmark Results:**
```
========================================================
           SPEAKER VERIFICATION BENCHMARK SUMMARY       
========================================================
Speaker 1 (Same-Speaker) Average Similarity: 0.6163
Speaker 2 (Same-Speaker) Average Similarity: 0.4271
Combined Same-Speaker Average Similarity:    0.5217
Different-Speaker (Cross) Average Similarity:0.1395
Separation Margin:                           0.3822
========================================================
[PASS] ECAPA-TDNN ONNX reliably discriminates real speakers with 0.3822 margin (>0.10).
```

---

## 🔐 Security & Privacy Architecture

- **Local-First Audio Processing**: Audio never leaves your computer for speaker verification. Feature extraction and gain gating occur entirely in-memory on the client WebAudio thread.
- **Fail-Safe Encryption**: All meeting transcripts and voice profiles are encrypted via AES-GCM 256-bit using Web Crypto API. Encryption keys are stored as non-extractable keys in IndexedDB. Any unencrypted/tampered data is rejected immediately.
- **Automatic Key Migration**: Seamlessly upgrades legacy JWK keys stored in `chrome.storage.local` to IndexedDB and wipes the unencrypted remnants.
- **Explicit Cloud Consent**: Audio chunks are only sent to Groq Whisper if the user explicitly enables transcription and provides an API key.

---

## 📊 Tech Stack Summary

| Area | Technologies |
|---|---|
| **Chrome Extension** | Manifest V3, React 18, TypeScript 5, Vite, Web Audio API (AudioWorklet) |
| **Styling & UI** | Tailwind CSS, Lucide Icons |
| **ML Inference** | ONNX Runtime Web (`onnxruntime-web`), WebAssembly (WASM) |
| **Speaker Model** | SpeechBrain ECAPA-TDNN (`spkrec-ecapa-voxceleb`), Hugging Face Model Hub |
| **STT Engines** | Groq Cloud (`whisper-large-v3-turbo`), Xenova Whisper Tiny ONNX |
| **Cryptography** | Web Crypto API (AES-GCM 256-bit), IndexedDB non-extractable keys |
| **Testing & CI** | Vitest (31 unit tests), PyTorch speaker verification benchmark suite |
| **Manifest Backend** | Node.js (ES Modules), HTTP, JSON, CORS |

---

## 📄 License & Maintainer

Maintained with ❤️ by **Rehan**. All rights reserved.
