#!/usr/bin/env bash
# Lists the icon file of each platform in src/config/platform_icons.ts with list_platform_icons.py.
#
#   scripts/list_platform_icons.sh [-n] [-h]
#
#   -n   dry run: report the files found, write nothing
#   -h   show this help
#
# The script refuses root.
set -euo pipefail

# Version and identity guards before anything else runs
if (( BASH_VERSINFO[0] < 4 )); then
    echo "ERROR: bash 4.0+ required (current: $BASH_VERSION)" >&2
    exit 1
fi

# The script writes a file a normal user needs to own afterward.
if [[ $EUID -eq 0 ]]; then
    echo "ERROR: do not run this with sudo, it creates files a normal user needs to own." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LISTER="$SCRIPT_DIR/list_platform_icons.py"
DRY_RUN=0

# Prints the usage text, which is this file's header comment.
usage() {
    sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d' | sed 's/^# \{0,1\}//'
}

while getopts ':nh' option; do
    case "$option" in
        n) DRY_RUN=1 ;;
        h) usage; exit 0 ;;
        *) echo "ERROR: unknown option -$OPTARG" >&2; usage >&2; exit 2 ;;
    esac
done
shift $(( OPTIND - 1 ))

if [[ ! -x "$LISTER" ]]; then
    echo "ERROR: $LISTER not found or not executable" >&2
    exit 1
fi

ARGS=()
if (( DRY_RUN )); then
    ARGS+=(-n)
fi

exec "$LISTER" "${ARGS[@]}" "$@"
