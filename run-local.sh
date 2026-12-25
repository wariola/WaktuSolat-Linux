#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="${ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}"
export WAKTU_SOLAT_FONT_DIR="${ROOT}/data/fonts"
exec /usr/bin/python3 -m waktu_solat "$@"
