"""
Reproducible exporter for SpeechBrain ECAPA-TDNN pretrained speaker verification model to ONNX.
Outputs an ONNX model that takes audio log-mel features [batch, time, 80]
and outputs 192-dimensional embeddings [batch, 192].
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import torch
import torch.onnx
import torch.nn as nn
import torch.nn.functional as F

from speechbrain.inference.speaker import EncoderClassifier


class EcapaOnnxWrapper(nn.Module):
    """
    Wraps SpeechBrain ECAPA-TDNN model for standard ONNX inference with sentence-level mean normalization.
    Takes log-mel spectrogram [batch, time, 80] and outputs [batch, 192].
    """
    def __init__(self, embedding_model: nn.Module):
        super().__init__()
        self.embedding_model = embedding_model

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        # features: [batch, time, 80]
        # Sentence-level mean normalization across time
        mean = features.mean(dim=1, keepdim=True)
        norm_features = features - mean
        
        # Compute embeddings from ECAPA-TDNN
        emb = self.embedding_model(norm_features)
        
        # Squeeze temporal dimension if 3D: [batch, 1, 192] -> [batch, 192]
        if emb.dim() == 3:
            emb = emb.squeeze(1)
        
        return emb


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export SpeechBrain ECAPA-TDNN to ONNX")
    parser.add_argument(
        "--output-dir",
        default="hearly-model/exports/speaker-ecapa",
        help="Directory to save the exported ONNX model and metadata",
    )
    parser.add_argument(
        "--source",
        default="speechbrain/spkrec-ecapa-voxceleb",
        help="SpeechBrain source model checkpoint",
    )
    return parser.parse_args()


def export_ecapa(output_dir: Path | str, source: str = "speechbrain/spkrec-ecapa-voxceleb") -> Path:
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = out_dir / "hearly-speaker-ecapa.onnx"
    json_path = out_dir / "hearly-speaker-ecapa.json"

    print(f"Loading pretrained model: {source}...")
    savedir = out_dir / "_cache"
    from speechbrain.utils.fetching import LocalStrategy
    classifier = EncoderClassifier.from_hparams(
        source=source,
        savedir=str(savedir),
        local_strategy=LocalStrategy.COPY,
    )
    assert classifier is not None, "Failed to initialize EncoderClassifier"
    
    embedding_model = classifier.mods.embedding_model.eval()
    wrapped_model = EcapaOnnxWrapper(embedding_model).eval()

    # Dummy log-mel feature: [1, 201, 80] (201 frames, 80 mel bins)
    dummy_input = torch.randn(1, 201, 80, dtype=torch.float32)

    # Test forward pass in PyTorch
    with torch.no_grad():
        test_out = wrapped_model(dummy_input)
        assert test_out.shape == (1, 192), f"Expected shape [1, 192], got {test_out.shape}"
        print(f"PyTorch verification passed: output shape = {test_out.shape}")

    print(f"Exporting to ONNX: {onnx_path}...")
    torch.onnx.export(
        wrapped_model,
        (dummy_input,),
        str(onnx_path),
        input_names=["features"],
        output_names=["embedding"],
        dynamic_axes={
            "features": {0: "batch", 1: "time"},
            "embedding": {0: "batch"},
        },
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )

    metadata = {
        "model": "speechbrain/spkrec-ecapa-voxceleb",
        "embedding_dim": 192,
        "sample_rate": 16000,
        "n_mels": 80,
        "n_fft": 400,
        "hop_length": 160,
        "win_length": 400,
        "f_min": 0,
        "f_max": 8000,
        "input_format": "normalized log-mel filterbank [batch, time, 80]",
        "output_format": "speaker embedding [batch, 192]",
    }
    json_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"Successfully exported ECAPA-TDNN ONNX model to {onnx_path}")
    print(f"Metadata written to {json_path}")
    return onnx_path


def main():
    args = parse_args()
    export_ecapa(args.output_dir, args.source)


if __name__ == "__main__":
    main()
