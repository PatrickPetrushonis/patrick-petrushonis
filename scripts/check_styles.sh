#!/usr/bin/env bash
set -euo pipefail

if (( BASH_VERSINFO[0] < 4 )); then
    echo "ERROR: bash 4.0+ required (current: $BASH_VERSION)" >&2
    exit 1
fi

# Runs check_styles.py from the project root. Arguments pass through, e.g. -p PROFILE_DIR.
# Usage: check_styles.sh [-p PROFILE_DIR] [-T]
# Exit status: that of check_styles.py.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

exec python3 -I "scripts/check_styles.py" "$@"
