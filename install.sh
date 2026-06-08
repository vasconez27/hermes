#!/usr/bin/env bash
# Hermes install script — curl -fsSL https://raw.githubusercontent.com/vasconez27/hermes/main/install.sh | bash
set -euo pipefail

REPO="vasconez27/hermes"
INSTALL_DIR="${HOME}/.local/bin"
MIN_PYTHON="3.10"

red()   { printf '\033[0;31m%s\033[0m\n' "$*"; }
green() { printf '\033[0;32m%s\033[0m\n' "$*"; }
bold()  { printf '\033[1m%s\033[0m\n' "$*"; }

bold "Installing Hermes — the agent that grows with you"
echo

# ── Python check ───────────────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    red "Error: Python 3 is required but was not found."
    echo "Install it from https://python.org and re-run this script."
    exit 1
fi

PY_VER=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
if python3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"; then
    echo "  Python $PY_VER ✓"
else
    red "Error: Python $MIN_PYTHON+ is required (found $PY_VER)."
    exit 1
fi

# ── pip install ────────────────────────────────────────────────────────────
echo "  Installing hermes-agent from GitHub..."
if python3 -m pip install --quiet --user "git+https://github.com/${REPO}.git"; then
    echo "  Package installed ✓"
else
    red "pip install failed. Try: python3 -m pip install git+https://github.com/${REPO}.git"
    exit 1
fi

# ── PATH reminder ──────────────────────────────────────────────────────────
mkdir -p "${INSTALL_DIR}"
if ! command -v hermes &>/dev/null; then
    echo
    echo "  Add this to your shell profile to use the 'hermes' command:"
    echo "    export PATH=\"\$HOME/.local/bin:\$PATH\""
fi

echo
green "Done!"
echo
bold "Next step:"
echo "  hermes setup"
