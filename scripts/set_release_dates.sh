#!/usr/bin/env bash
# Sets the publishDate of every section of one volume to the public release schedule with
# set_release_dates.py. -n makes the run a dry run.
#
#   scripts/set_release_dates.sh [-n] [-r DATE] [-T TIME] [-z ZONE] [-h] VOLUME [OPTIONS]
#
#   -n   dry run: check everything and write nothing
#   -r   first release date, YYYY-MM-DD; without it RELEASE_<VOLUME> from scripts/prose.env
#   -T   release time, HH:MM
#   -z   IANA time zone of the release time
#   -h   show this help
#
# Without -T and -z the script's own defaults apply. OPTIONS after VOLUME go to the script after
# the ones set here. The script refuses root.
set -euo pipefail

# Version and identity guards before anything else runs
if (( BASH_VERSINFO[0] < 4 )); then
    echo "ERROR: bash 4.0+ required (current: $BASH_VERSION)" >&2
    exit 1
fi

# The script rewrites files a normal user needs to own afterward.
if [[ $EUID -eq 0 ]]; then
    echo "ERROR: do not run this with sudo, it creates files a normal user needs to own." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTER="$SCRIPT_DIR/set_release_dates.py"
CONFIG="$SCRIPT_DIR/prose.env"
DRY_RUN=0
RELEASE=""
CLOCK=""
ZONE=""

# Prints the usage text, which is this file's header comment.
usage() {
    sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d' | sed 's/^# \{0,1\}//'
}

while getopts ':nr:T:z:h' option; do
    case "$option" in
        n) DRY_RUN=1 ;;
        r) RELEASE="$OPTARG" ;;
        T) CLOCK="$OPTARG" ;;
        z) ZONE="$OPTARG" ;;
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

if [[ ! -x "$SETTER" ]]; then
    echo "ERROR: $SETTER not found or not executable" >&2
    exit 1
fi

# The first release date of the volume comes from prose.env when -r is not given.
if [[ -z "$RELEASE" && -f "$CONFIG" ]]; then
    # shellcheck source=/dev/null
    source "$CONFIG"
    name="RELEASE_${VOLUME}"
    RELEASE="${!name:-}"
fi
if [[ -z "$RELEASE" ]]; then
    echo "ERROR: no first release date; give -r DATE or set RELEASE_${VOLUME} in $CONFIG" >&2
    exit 2
fi

ARGS=(-v "$VOLUME" -r "$RELEASE")
if [[ -n "$CLOCK" ]]; then
    ARGS+=(-T "$CLOCK")
fi
if [[ -n "$ZONE" ]]; then
    ARGS+=(-z "$ZONE")
fi
if (( DRY_RUN )); then
    ARGS+=(-n)
fi

exec "$SETTER" "${ARGS[@]}" "$@"
