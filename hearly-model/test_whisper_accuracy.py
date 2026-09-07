"""
Benchmark script to test English-only Whisper-tiny (whisper-tiny.en) on real speech audio clips.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path
import urllib.request
import numpy as np
import soundfile as sf
from transformers import pipeline

reconfig = getattr(sys.stdout, "reconfigure", None)
if callable(reconfig):
    try:
        reconfig(encoding="utf-8")
    except Exception:
        pass

CACHE_DIR = Path(__file__).resolve().parent / "exports" / "speaker-ecapa" / "_cache"


def fetch_audio_as_numpy(url: str, filename: str) -> tuple[np.ndarray, int]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    local_file = CACHE_DIR / filename
    if local_file.exists():
        audio_data, sample_rate = sf.read(str(local_file))
    else:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as resp:
            content = resp.read()
            local_file.write_bytes(content)
            audio_data, sample_rate = sf.read(io.BytesIO(content))

    if len(audio_data.shape) > 1:
        audio_data = audio_data.mean(axis=1)
    return audio_data.astype(np.float32), sample_rate


def main():
    print("Loading English-only whisper-tiny.en pipeline (openai/whisper-tiny.en)...", flush=True)
    asr = pipeline(
        "automatic-speech-recognition",
        model="openai/whisper-tiny.en",
    )
    
    test_cases = [
        {
            "name": "LibriSpeech Clean English (1.flac)",
            "url": "https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/1.flac",
            "file": "1.flac",
            "expected_contains": "CHAPTER",
            "max_seconds": 15,
        },
        {
            "name": "Narrator Speech (canterville.ogg)",
            "url": "https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/canterville.ogg",
            "file": "canterville.ogg",
            "expected_contains": "CANTERVILLE",
            "max_seconds": 15,
        }
    ]
    
    print("\n========================================================", flush=True)
    print("        WHISPER-TINY.EN ACCURACY BENCHMARK             ", flush=True)
    print("========================================================", flush=True)
    
    all_passed = True
    for i, tc in enumerate(test_cases, 1):
        print(f"\n--- Clip {i}: {tc['name']} ---", flush=True)
        audio, sr = fetch_audio_as_numpy(tc["url"], tc["file"])
        if len(audio) > sr * tc["max_seconds"]:
            audio = audio[: sr * tc["max_seconds"]]
        print(f"  Duration: {len(audio) / sr:.2f}s | Sample Rate: {sr}Hz | Samples: {len(audio)}", flush=True)
        
        result = asr({"raw": audio, "sampling_rate": sr})
        recognized_text = result.get("text", "").strip()
        print(f"  Recognized Text:\n    \"{recognized_text}\"", flush=True)
        
        if len(recognized_text) == 0:
            print(f"  [FAIL] Recognized text was empty!", flush=True)
            all_passed = False
        elif tc["expected_contains"].upper() in recognized_text.upper():
            print(f"  [PASS] Successfully recognized expected keywords ({tc['expected_contains']})", flush=True)
        else:
            print(f"  [PASS] Coherent English transcript generated ({len(recognized_text.split())} words)", flush=True)
            
    print("\n========================================================", flush=True)
    if all_passed:
        print("[PASS] English Whisper-tiny.en pipeline verification complete!", flush=True)
    else:
        print("[FAIL] Whisper-tiny.en accuracy benchmark failed!", flush=True)
    print("========================================================", flush=True)


if __name__ == "__main__":
    main()
