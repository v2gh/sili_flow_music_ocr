#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -z "${SILICON_API_TOKEN:-}" && -f "$HOME/.zshrc" ]] && command -v zsh >/dev/null 2>&1; then
  SILICON_API_TOKEN="$(zsh -lc 'source ~/.zshrc >/dev/null 2>&1; print -r -- ${SILICON_API_TOKEN:-}')"
  export SILICON_API_TOKEN
fi

if [[ -z "${SILICON_API_TOKEN:-}" && -z "${SILICONFLOW_API_KEY:-}" ]]; then
  echo "Missing SILICON_API_TOKEN. Run: export SILICON_API_TOKEN=sk-..." >&2
  exit 1
fi

unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY

python3 scripts/create_samples.py >/dev/null

python3 - <<'PY'
from siliconflow_ocr import recognize_image, transcribe_audio

image_result = recognize_image(
    "samples/test_ocr.png",
    prompt="<image>\nExtract all readable text. Preserve the original order, line breaks, and punctuation. Do not add explanations.",
)
audio_result = transcribe_audio("samples/test_audio.wav")

print("== Python API Image OCR ==")
print(image_result)
print()
print("== Python API Audio Transcription ==")
print(audio_result)
PY
