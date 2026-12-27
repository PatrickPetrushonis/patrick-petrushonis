#!/usr/bin/env bash
# Converts one volume's manuscript with convert_prose_from_odt.py, finding the .odt by volume number
# from scripts/prose.env. The run is a dry run unless -w is given.
#
#   scripts/convert_prose.sh [-w] [-l] [-h] VOLUME [CONVERTER OPTIONS]
#
#   -w   write the files; without it the converter runs with -n and writes nothing
#   -l   print the manuscript location of VOLUME and exit
#   -h   show this help
#
# scripts/prose.env holds MANUSCRIPT_TEMPLATE, a path, file:// URL or smb:// URL in which {N} stands
# for the volume number, and, per volume, RELEASE_<N> (first release date) and TOGETHER_<N>
# (sections that release together); scripts/prose.env.example shows the layout. Options after
# VOLUME go to the converter after the ones taken from prose.env, so they take precedence.
set -euo pipefail

# Version and identity guards before anything else runs
if (( BASH_VERSINFO[0] < 4 )); then
    echo "ERROR: bash 4.0+ required (current: $BASH_VERSION)" >&2
    exit 1
fi

# The converter writes files a normal user needs to own afterward.
if [[ $EUID -eq 0 ]]; then
    echo "ERROR: do not run this with sudo, it creates files a normal user needs to own." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONVERTER="$SCRIPT_DIR/convert_prose_from_odt.py"
CONFIG="$SCRIPT_DIR/prose.env"
MANUSCRIPT_TEMPLATE=""
WRITE=0
LIST=0

# Prints the usage text, which is this file's header comment.
usage() {
    sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d' | sed 's/^# \{0,1\}//'
}

# Prints the manuscript location of volume $1 with {N} replaced by the volume number.
manuscript_for() {
    printf '%s\n' "${MANUSCRIPT_TEMPLATE//\{N\}/$1}"
}

# Prints the value of the variable named $1_$2, or nothing when it is not set.
config_value() {
    local name="${1}_${2}"
    printf '%s' "${!name:-}"
}

while getopts ':wlh' option; do
    case "$option" in
        w) WRITE=1 ;;
        l) LIST=1 ;;
        h) usage; exit 0 ;;
        *) echo "ERROR: unknown option -$OPTARG" >&2; usage >&2; exit 2 ;;
    esac
done
shift $(( OPTIND - 1 ))

if (( $# < 1 )); then
    echo "ERROR: VOLUME is required" >&2
    usage >&2
    exit 2
fi
volume="$1"
shift
if [[ ! $volume =~ ^[1-9][0-9]*$ ]]; then
    echo "ERROR: VOLUME must be a whole number of 1 or more (got: $volume)" >&2
    exit 2
fi

if [[ ! -f "$CONFIG" ]]; then
    echo "ERROR: $CONFIG not found; copy prose.env.example to prose.env and edit it" >&2
    exit 1
fi
# shellcheck source=/dev/null
source "$CONFIG"
if [[ -z "$MANUSCRIPT_TEMPLATE" ]]; then
    echo "ERROR: MANUSCRIPT_TEMPLATE is empty in $CONFIG" >&2
    exit 1
fi
manuscript="$(manuscript_for "$volume")"

if (( LIST )); then
    echo "$manuscript"
    exit 0
fi

args=(-v "$volume")
release="$(config_value RELEASE "$volume")"
together="$(config_value TOGETHER "$volume")"
if [[ -n "$release" ]]; then
    args+=(-r "$release")
fi
if [[ -n "$together" ]]; then
    args+=(-t "$together")
fi
if (( ! WRITE )); then
    args+=(-n)
fi

echo "manuscript: $manuscript"
exec "$CONVERTER" "$manuscript" "${args[@]}" "$@"
