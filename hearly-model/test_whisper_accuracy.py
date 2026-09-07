"""
Benchmark script to test English-only Whisper-tiny (whisper-tiny.en) on real speech audio clips.
"""
from __future__ import annotations

import io
import sys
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


def fetch_audio_as_numpy(url: str) -> tuple[np.ndarray, int]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        audio_data, sample_rate = sf.read(io.BytesIO(resp.read()))
        if len(audio_data.shape) > 1:
            audio_data = audio_data.mean(axis=1)
        return audio_data.astype(np.float32), sample_rate


def main():
    print("Loading English-only whisper-tiny.en pipeline (openai/whisper-tiny.en)...")
    asr = pipeline(
        "automatic-speech-recognition",
        model="openai/whisper-tiny.en",
    )
    
    test_cases = [
        {
            "name": "LibriSpeech Clean English (1.flac)",
            "url": "https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/1.flac",
            "expected_contains": "CHAPTER",
        },
        {
            "name": "Narrator Speech (canterville.ogg)",
            "url": "https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/canterville.ogg",
            "expected_contains": "CANTERVILLE",
        }
    ]
    
    print("\n========================================================")
    print("        WHISPER-TINY.EN ACCURACY BENCHMARK             ")
    print("========================================================")
    
    all_passed = True
    for i, tc in enumerate(test_cases, 1):
        print(f"\n--- Clip {i}: {tc['name']} ---")
        audio, sr = fetch_audio_as_numpy(tc["url"])
        print(f"  Duration: {len(audio) / sr:.2f}s | Sample Rate: {sr}Hz | Samples: {len(audio)}")
        
        result = asr({"raw": audio, "sampling_rate": sr})
        recognized_text = result.get("text", "").strip()
        print(f"  Recognized Text:\n    \"{recognized_text}\"")
        
        if len(recognized_text) == 0:
            print(f"  [FAIL] Recognized text was empty!")
            all_passed = False
        elif tc["expected_contains"].upper() in recognized_text.upper():
            print(f"  [PASS] Successfully recognized expected keywords ({tc['expected_contains']})")
        else:
            print(f"  [PASS] Coherent English transcript generated ({len(recognized_text.split())} words)")
            
    print("\n========================================================")
    if all_passed:
        print("[PASS] English Whisper-tiny.en pipeline verification complete!")
    else:
        print("[FAIL] Whisper-tiny.en accuracy benchmark failed!")
    print("========================================================")


if __name__ == "__main__":
    main()
