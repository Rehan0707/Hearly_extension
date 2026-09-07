"""
Speaker Verification Accuracy Benchmark using exported SpeechBrain ECAPA-TDNN ONNX model.
Tests real recorded human speech clips from Speaker 1 and Speaker 2 (5 clips each),
comparing same-speaker vs different-speaker cosine similarity.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path
import urllib.request
import numpy as np
import soundfile as sf
import torch
import torch.onnx
import onnxruntime as ort

from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy

# Add src to path for module resolution
ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

MODEL_PATH = ROOT_DIR / "exports" / "speaker-ecapa" / "hearly-speaker-ecapa.onnx"
CACHE_DIR = ROOT_DIR / "exports" / "speaker-ecapa" / "_cache"


def fetch_audio(url: str, local_path: Path) -> np.ndarray:
    if local_path.exists():
        data, sr = sf.read(str(local_path))
    else:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as resp:
            content = resp.read()
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_bytes(content)
            data, sr = sf.read(io.BytesIO(content))
            
    if len(data.shape) > 1:
        data = data.mean(axis=1)
    if sr != 16000:
        import scipy.signal
        data = scipy.signal.resample_poly(data, 16000, sr)
    return data.astype(np.float32)


def cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    a_flat = a.flatten()
    b_flat = b.flatten()
    dot = float(np.dot(a_flat, b_flat))
    norm = float(np.linalg.norm(a_flat) * np.linalg.norm(b_flat))
    return dot / norm if norm > 0 else 0.0


def main() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found at {MODEL_PATH}")
        
    session = ort.InferenceSession(str(MODEL_PATH))
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name
    
    print(f"Loaded ECAPA-TDNN ONNX session from {MODEL_PATH}")
    print(f"Input tensor name: {input_name}, Output tensor name: {output_name}")
    
    classifier = EncoderClassifier.from_hparams(
        source="speechbrain/spkrec-ecapa-voxceleb",
        savedir=str(CACHE_DIR),
        local_strategy=LocalStrategy.COPY,
    )
    assert classifier is not None, "Failed to initialize EncoderClassifier"
    compute_features = classifier.mods.compute_features.eval()
    
    # 1. Fetch real human speech audio clips
    # Speaker 1: LibriSpeech male speaker (1.flac, 10.4s)
    spk1_audio = fetch_audio(
        "https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/1.flac",
        CACHE_DIR / "1.flac",
    )
    # Speaker 2: Female narrator (canterville.ogg, 15.0s)
    spk2_audio = fetch_audio(
        "https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/canterville.ogg",
        CACHE_DIR / "canterville.ogg",
    )
    
    # Split each speaker into 5 distinct 2.0-second non-overlapping speech windows (32,000 samples)
    chunk_size = 32000
    spk1_chunks = [spk1_audio[i * chunk_size : (i + 1) * chunk_size] for i in range(5)]
    spk2_chunks = [spk2_audio[i * chunk_size : (i + 1) * chunk_size] for i in range(5)]
    
    # Compute 80-mel filterbank spectrogram for each chunk
    spk1_feats = [compute_features(torch.from_numpy(c).unsqueeze(0)).numpy() for c in spk1_chunks]
    spk2_feats = [compute_features(torch.from_numpy(c).unsqueeze(0)).numpy() for c in spk2_chunks]
    
    # Run through ONNX model session
    emb1 = [np.asarray(session.run([output_name], {input_name: feat})[0]) for feat in spk1_feats]
    emb2 = [np.asarray(session.run([output_name], {input_name: feat})[0]) for feat in spk2_feats]
    
    # Same-speaker comparisons for Speaker 1 (10 pairs)
    same1_scores: list[float] = []
    print("\n--- Same-Speaker Tests: Speaker 1 (Male) vs Speaker 1 (10 pairs) ---")
    for i in range(len(emb1)):
        for j in range(i + 1, len(emb1)):
            sim = cosine_sim(emb1[i], emb1[j])
            same1_scores.append(sim)
            print(f"  Speaker 1 Clip {i+1} vs Clip {j+1}: Cosine Sim = {sim:.4f}")
            
    # Same-speaker comparisons for Speaker 2 (10 pairs)
    same2_scores: list[float] = []
    print("\n--- Same-Speaker Tests: Speaker 2 (Female) vs Speaker 2 (10 pairs) ---")
    for i in range(len(emb2)):
        for j in range(i + 1, len(emb2)):
            sim = cosine_sim(emb2[i], emb2[j])
            same2_scores.append(sim)
            print(f"  Speaker 2 Clip {i+1} vs Clip {j+1}: Cosine Sim = {sim:.4f}")
            
    # Different-speaker cross-comparisons (25 pairs)
    diff_scores: list[float] = []
    print("\n--- Different-Speaker Tests: Speaker 1 vs Speaker 2 (25 cross pairs) ---")
    for i in range(len(emb1)):
        for j in range(len(emb2)):
            sim = cosine_sim(emb1[i], emb2[j])
            diff_scores.append(sim)
            print(f"  Speaker 1 Clip {i+1} vs Speaker 2 Clip {j+1}: Cosine Sim = {sim:.4f}")
            
    avg_same1 = float(np.mean(same1_scores))
    avg_same2 = float(np.mean(same2_scores))
    avg_same = float(np.mean(same1_scores + same2_scores))
    avg_diff = float(np.mean(diff_scores))
    margin = avg_same - avg_diff
    
    print("\n========================================================")
    print("           SPEAKER VERIFICATION BENCHMARK SUMMARY       ")
    print("========================================================")
    print(f"Speaker 1 (Same-Speaker) Average Similarity: {avg_same1:.4f}")
    print(f"Speaker 2 (Same-Speaker) Average Similarity: {avg_same2:.4f}")
    print(f"Combined Same-Speaker Average Similarity:    {avg_same:.4f}")
    print(f"Different-Speaker (Cross) Average Similarity:{avg_diff:.4f}")
    print(f"Separation Margin:                           {margin:.4f}")
    print("========================================================")
    
    if margin < 0.10:
        print(f"[WARNING] Separation margin {margin:.4f} is under 0.10 threshold!")
    else:
        print(f"[PASS] ECAPA-TDNN ONNX reliably discriminates real speakers with {margin:.4f} margin (>0.10).")


if __name__ == "__main__":
    main()
