#!/usr/bin/env bash
# One-time WSL/Linux environment setup for qbound.
set -uo pipefail

VENV="$HOME/venvs/qbound"

if [ ! -x "$VENV/bin/python" ]; then
    python3 -m venv "$VENV"
    if [ ! -x "$VENV/bin/pip" ]; then
        # Ubuntu without python3-venv's ensurepip: bootstrap pip manually
        echo "ensurepip unavailable; bootstrapping pip via get-pip.py"
        python3 -m venv --without-pip "$VENV"
        curl -sS https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py
        "$VENV/bin/python" /tmp/get-pip.py
    fi
fi

"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install --quiet numpy scipy numba pandas matplotlib pyyaml pytest

"$VENV/bin/python" - <<'EOF'
import numpy, scipy, numba, pandas, matplotlib, yaml, pytest, sys
print("venv ready")
print("python", sys.version.split()[0])
print("numpy", numpy.__version__, "| scipy", scipy.__version__, "| numba", numba.__version__)
EOF
