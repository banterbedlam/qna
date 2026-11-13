#!/usr/bin/env bash
set -euo pipefail

voice_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
voice_python="${VOICE_PYTHON:-python3}"

for voice_command in "$voice_python" ffmpeg ffprobe; do
  if ! command -v "$voice_command" >/dev/null 2>&1; then
    printf 'Missing %s. On Debian install python3, python3-venv, and ffmpeg.\n' "$voice_command" >&2
    exit 2
  fi
done

if ! "$voice_python" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  printf 'Voice tooling requires Python 3.10 or later. Set VOICE_PYTHON to a compatible interpreter.\n' >&2
  exit 2
fi

if [ ! -x "$voice_directory/.venv/bin/python" ]; then
  if ! "$voice_python" -m venv "$voice_directory/.venv"; then
    printf 'Could not create the voice virtual environment. Install Debian python3-venv and check directory permissions.\n' >&2
    exit 2
  fi
fi

export PIP_CACHE_DIR="${PIP_CACHE_DIR:-$voice_directory/.cache/pip}"
export PIP_DISABLE_PIP_VERSION_CHECK=1

if ! "$voice_directory/.venv/bin/python" -m pip install --timeout 15 --retries 1 --only-binary=piper-tts -r "$voice_directory/requirements.txt"; then
  printf 'Could not install pinned voice dependencies. Check your package index/network or provide an offline wheelhouse through PIP_FIND_LINKS and PIP_NO_INDEX. No voice generation was performed.\n' >&2
  exit 2
fi

"$voice_directory/.venv/bin/python" -m pip freeze > "$voice_directory/environment.txt"
"$voice_directory/.venv/bin/python" "$voice_directory/bootstrap.py" "$@"
printf 'Setup complete. Use %s/.venv/bin/python %s/generate.py --dry-run --all\n' "$voice_directory" "$voice_directory"
