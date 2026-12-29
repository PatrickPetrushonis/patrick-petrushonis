#!/usr/bin/env bash
# Exports one volume's sections for Royal Road, Patreon and Ream with export_prose.py and
# overwrites the files already there. -n makes the run a dry run.
#
#   scripts/export_prose.sh [-n] [-p PLATFORM] [-z ZONE] [-d DIR] [-h] VOLUME [OPTIONS]
#
#   -n   dry run: check everything and write nothing
#   -p   platform of the schedule table: royalroad, patreon, ream or all
#   -z   IANA time zone of the schedule
#   -d   output directory in place of exports/volume-N
#   -h   show this help
#
# Without -p and -z the exporter's own defaults apply. OPTIONS after VOLUME go to the exporter
# after the ones set here. The files go to exports/volume-N, which git ignores; the exporter
# refuses root and any destination inside the repository that is not under exports/.
set -euo pipefail

# Version and identity guards before anything else runs
if (( BASH_VERSINFO[0] < 4 )); then
    echo "ERROR: bash 4.0+ required (current: $BASH_VERSION)" >&2
    exit 1
fi

# The exporter writes files a normal user needs to own afterward.
if [[ $EUID -eq 0 ]]; then
    echo "ERROR: do not run this with sudo, it creates files a normal user needs to own." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXPORTER="$SCRIPT_DIR/export_prose.py"
DRY_RUN=0
PLATFORM=""
ZONE=""
DEST=""

# Prints the usage text, which is this file's header comment.
usage() {
    sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d' | sed 's/^# \{0,1\}//'
}

while getopts ':np:z:d:h' option; do
    case "$option" in
        n) DRY_RUN=1 ;;
        p) PLATFORM="$OPTARG" ;;
        z) ZONE="$OPTARG" ;;
        d) DEST="$OPTARG" ;;
        h) usage; exit 0 ;;
        :) echo "ERROR: option -$OPTARG needs a value" >&2; usage >&2; exit 2 ;;
        *) echo "ERROR: unknown option -$OPTARG" >&2; usage >&2; exit 2 ;;
    esac
done
shift $(( OPTIND - 1 ))

if (( $# < 1 )); then
    echo "ERROR: VOLUME is required" >&2
    usage >&2
    exit 2
fi
VOLUME="$1"
shift
if [[ ! $VOLUME =~ ^[1-9][0-9]*$ ]]; then
    echo "ERROR: VOLUME must be a whole number of 1 or more (got: $VOLUME)" >&2
    exit 2
fi

if [[ ! -x "$EXPORTER" ]]; then
    echo "ERROR: $EXPORTER not found or not executable" >&2
    exit 1
fi

ARGS=(-v "$VOLUME" -f)
if [[ -n "$PLATFORM" ]]; then
    ARGS+=(-p "$PLATFORM")
fi
if [[ -n "$ZONE" ]]; then
    ARGS+=(-z "$ZONE")
fi
if [[ -n "$DEST" ]]; then
    ARGS+=(-d "$DEST")
fi
if (( DRY_RUN )); then
    ARGS+=(-n)
fi

exec "$EXPORTER" "${ARGS[@]}" "$@"
