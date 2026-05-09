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

echo "== Image OCR =="
python3 -m siliconflow_ocr.cli image samples/test_ocr.png \
  --model "${SILICONFLOW_VISION_MODEL:-deepseek-ai/DeepSeek-OCR}" \
  --prompt "<image>
Extract all readable text. Preserve the original order, line breaks, and punctuation. Do not add explanations."

echo
echo "== Audio Transcription =="
python3 -m siliconflow_ocr.cli audio samples/test_audio.wav \
  --model "${SILICONFLOW_AUDIO_MODEL:-FunAudioLLM/SenseVoiceSmall}"
