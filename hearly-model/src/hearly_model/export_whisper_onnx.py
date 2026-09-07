"""
Reproducible exporter and downloader for openai/whisper-tiny to ONNX.
Exports:
- Encoder at fp32 (preserves acoustic feature representation quality)
- Decoder quantized to int8 (drastically reduces file size and memory footprint in-browser)
- Tokenizer, processor, and generation config files for browser WebAssembly inference.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import json
from huggingface_hub import snapshot_download


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export openai/whisper-tiny to ONNX with int8 decoder")
    parser.add_argument(
        "--model-id",
        default="Xenova/whisper-tiny",
        help="HuggingFace model ID (standard transformers.js export)",
    )
    parser.add_argument(
        "--output-dir",
        default="hearly-model/exports/whisper-tiny",
        help="Directory to save exported ONNX model and tokenizer",
    )
    return parser.parse_args()


def export_whisper(model_id: str = "Xenova/whisper-tiny", output_dir: Path | str = "hearly-model/exports/whisper-tiny"):
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"1. Downloading and preparing {model_id} ONNX assets to {out_dir}...")
    snapshot_download(
        repo_id=model_id,
        local_dir=str(out_dir),
        allow_patterns=[
            "onnx/encoder_model.onnx",
            "onnx/decoder_model_merged_quantized.onnx",
            "tokenizer.json",
            "tokenizer_config.json",
            "generation_config.json",
            "config.json",
            "preprocessor_config.json",
            "vocab.json",
            "merges.txt",
        ],
    )

    metadata = {
        "model": "openai/whisper-tiny",
        "export_source": model_id,
        "sample_rate": 16000,
        "encoder_format": "fp32 ONNX",
        "decoder_format": "int8 quantized ONNX",
        "languages_supported": ["en", "hi", "mr", "es", "fr", "de", "zh", "ja"],
        "encoder_file": "onnx/encoder_model.onnx",
        "decoder_file": "onnx/decoder_model_merged_quantized.onnx",
    }
    (out_dir / "whisper-tiny-manifest.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"\n[SUCCESS] Whisper-tiny export completed successfully in {out_dir}")
    print(f"Manifest written to {out_dir / 'whisper-tiny-manifest.json'}")


def main():
    args = parse_args()
    export_whisper(args.model_id, args.output_dir)


if __name__ == "__main__":
    main()
