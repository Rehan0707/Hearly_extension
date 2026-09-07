import io
import math
import urllib.request
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy

CACHE_DIR = Path("hearly-model/exports/speaker-ecapa/_cache")
AUDIO_PATH = CACHE_DIR / "1.flac"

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

# SpeechBrain Reference Feature Extraction
def compute_speechbrain_features(wav: np.ndarray, classifier) -> np.ndarray:
    t = torch.from_numpy(wav).unsqueeze(0)
    feats = classifier.mods.compute_features(t)
    return feats.squeeze(0).cpu().numpy()

# JavaScript Aligned toLogMel Simulation (Fixed)
def compute_js_to_log_mel(samples: np.ndarray) -> np.ndarray:
    N_FFT = 400
    HOP_LENGTH = 160
    N_MELS = 80
    TARGET_SAMPLE_RATE = 16000
    F_MIN = 0.0
    F_MAX = 8000.0

    # 1. Mel scale & Filterbank
    def hz_to_mel(hz):
        return 2595.0 * math.log10(1.0 + hz / 700.0)

    def mel_to_hz(mel):
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    mel_points = np.linspace(hz_to_mel(F_MIN), hz_to_mel(F_MAX), N_MELS + 2)
    hz_points = np.array([mel_to_hz(m) for m in mel_points])
    bands = hz_points[1:] - hz_points[:-1]
    band = bands[:-1]
    f_central = hz_points[1:-1]

    bin_count = N_FFT // 2 + 1  # 201
    all_freqs = np.linspace(0, TARGET_SAMPLE_RATE // 2, bin_count)

    # Filterbank matrix [bin_count, N_MELS]
    fbank_matrix = np.zeros((bin_count, N_MELS), dtype=np.float32)
    for m in range(N_MELS):
        slope = (all_freqs - f_central[m]) / band[m]
        left_side = slope + 1.0
        right_side = -slope + 1.0
        tri = np.maximum(0.0, np.minimum(left_side, right_side))
        fbank_matrix[:, m] = tri

    # 2. Periodic Hamming Window: w[n] = 0.54 - 0.46 * cos(2*pi*n / N)
    hamming_window = np.array([
        0.54 - 0.46 * math.cos((2.0 * math.pi * n) / N_FFT)
        for n in range(N_FFT)
    ], dtype=np.float32)

    # 3. STFT Center Padding: pad N_FFT // 2 on both sides
    pad_len = N_FFT // 2
    padded = np.pad(samples, (pad_len, pad_len), mode="constant")
    frame_count = (len(padded) - N_FFT) // HOP_LENGTH + 1
    
    # Power spectrogram
    linear_fbanks = np.zeros((frame_count, N_MELS), dtype=np.float32)
    for i in range(frame_count):
        start = i * HOP_LENGTH
        frame = padded[start : start + N_FFT] * hamming_window
        # Real FFT of frame (length 400 -> 201 bins)
        spec = np.fft.rfft(frame, n=N_FFT)
        power_spec = (spec.real ** 2 + spec.imag ** 2).astype(np.float32)
        linear_fbanks[i] = np.dot(power_spec, fbank_matrix)

    # 4. dB conversion with clamp and top_db
    x_db = 10.0 * np.log10(np.maximum(1e-10, linear_fbanks))
    max_db = np.max(x_db) - 80.0
    x_db = np.maximum(x_db, max_db)
    return x_db.astype(np.float32)

def main():
    audio = fetch_audio("https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/1.flac", AUDIO_PATH)
    # Take a 1.0 second test window (16000 samples)
    snippet = audio[:16000]

    classifier = EncoderClassifier.from_hparams(
        source="speechbrain/spkrec-ecapa-voxceleb",
        savedir=str(CACHE_DIR),
        local_strategy=LocalStrategy.COPY,
    )

    sb_feats = compute_speechbrain_features(snippet, classifier)
    js_feats = compute_js_to_log_mel(snippet)

    print("=" * 65)
    print("      FEATURE EXTRACTION COMPARISON (SPEECHBRAIN vs JS)      ")
    print("=" * 65)
    print(f"SpeechBrain Shape: {list(sb_feats.shape)}")
    print(f"JS toLogMel Shape: {list(js_feats.shape)}")
    print("-" * 65)
    print("First 5 values of Frame 0:")
    print(f"{'Index':<8} | {'SpeechBrain':<20} | {'JS toLogMel':<20} | {'Diff':<12}")
    print("-" * 65)
    for idx in range(5):
        sb_val = float(sb_feats[0, idx])
        js_val = float(js_feats[0, idx])
        diff = abs(sb_val - js_val)
        print(f"{idx:<8} | {sb_val:<20.6f} | {js_val:<20.6f} | {diff:<12.6e}")
    print("=" * 65)
    max_diff = np.max(np.abs(sb_feats - js_feats))
    print(f"Max absolute difference across all {sb_feats.size} values: {max_diff:.6e}")
    if max_diff < 1e-3:
        print("[MATCH] JS toLogMel and SpeechBrain compute_features are numerically identical!")
    else:
        print(f"[MISMATCH] Difference {max_diff:.6e} exceeds tolerance.")

if __name__ == "__main__":
    main()
