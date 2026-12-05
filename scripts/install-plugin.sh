#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_PLUGIN="${REPO_ROOT}/plugin/google-ai-stack"
TARGET_PLUGIN="${HOME}/.gemini/config/plugins/google-ai-stack"

if [[ ! -d "${SOURCE_PLUGIN}" ]]; then
  echo "Error: Plugin source not found at ${SOURCE_PLUGIN}" >&2
  exit 1
fi

mkdir -p "$(dirname "${TARGET_PLUGIN}")"
rm -rf "${TARGET_PLUGIN}"
cp -R "${SOURCE_PLUGIN}" "${TARGET_PLUGIN}"

find "${TARGET_PLUGIN}" -type f -name "*.md" | while IFS= read -r md_file; do
  if command -v python3 >/dev/null 2>&1; then
    python3 - "${md_file}" "${REPO_ROOT}" <<'PYEOF'
import pathlib, sys
path = pathlib.Path(sys.argv[1])
root = sys.argv[2]
path.write_text(path.read_text(encoding="utf-8").replace("__GOOGLE_AI_HUB_PATH__", root), encoding="utf-8")
PYEOF
  else
    ESCAPED_ROOT="$(printf '%s\n' "${REPO_ROOT}" | sed -e 's/[\/&]/\\&/g')"
    sed -i.bak "s/__GOOGLE_AI_HUB_PATH__/${ESCAPED_ROOT}/g" "${md_file}"
    rm -f "${md_file}.bak"
  fi
done

echo "Installed google-ai-stack plugin to ${TARGET_PLUGIN}"
echo "Configured hub path: ${REPO_ROOT}"
