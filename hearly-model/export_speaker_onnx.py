#!/usr/bin/env python3
"""
CLI wrapper for SpeechBrain ECAPA-TDNN ONNX export.
"""
import sys
from pathlib import Path

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from hearly_model.export_speaker_onnx import main

if __name__ == "__main__":
    main()
