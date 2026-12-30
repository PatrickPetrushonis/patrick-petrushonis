#!/usr/bin/env python3
# Sets the publishDate of every section of one volume to the public release schedule, changing
# no other line of any file.
#
#   scripts/set_release_dates.py -v 1 -r 2027-02-01
#
# The public schedule is the one the website and Royal Road share. Counting from the first
# release date (day 0), in reading order:
#   batch   sections up to and including the one that brings the running word count to
#           BATCH_WORDS, two a day;
#   ramp    one section every RAMP_STEP days until the running word count reaches RAMP_WORDS;
#   middle  one section every MIDDLE_STEP days while the day is before MIDDLE_DAYS;
#   weekly  one section a week from day MIDDLE_DAYS.
# The words of a section are counted as export_prose.py counts them. Every release is at --time
# in --zone, so a release keeps its clock time across a daylight-saving change and its UTC
# offset follows the date. export_prose.py derives the Patreon and Ream dates from these.
# Refuses root, a volume folder that is not under src/prose/, a file without exactly one
# publishDate line and one order line, a run another process is making against the same volume,
# and orders that are not 1 to N; writes nothing unless every file passes. Running it a second
# time changes nothing.
import argparse
import errno
import fcntl
import hashlib
import os
import re
import sys
import tempfile
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import List, NamedTuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

if sys.version_info < (3, 9):
    sys.exit(f'ERROR: Python 3.9+ required (current: {sys.version.split()[0]})')

SITE = Path(__file__).resolve().parent.parent
BATCH_WORDS = 10000    # the Rising Stars entry minimum, per one author's 2023 post (Royal Road has not confirmed it)
RAMP_WORDS = 20000     # the size that post calls ideal
BATCH_PER_DAY = 2      # Royal Road advises no more than two chapters a day
RAMP_STEP = 2
MIDDLE_STEP = 3
MIDDLE_DAYS = 42       # six weeks, the longest time on the Rising Stars list
WEEK = 7
LOG_TAGS = ('<div class="prose__log">', '</div>')
PUBLISH_RE = re.compile(r'^publishDate: \S+$')
ORDER_RE = re.compile(r'^order: ([0-9]+)$')


class Target(NamedTuple):
    path: Path
    order: int
    words: int
    lines: List[str]
    index: int        # position of the publishDate line in lines


def die(message):
    """Prints message to stderr as a refusal and exits with status 1."""
    print('REFUSED: ' + message, file=sys.stderr)
    sys.exit(1)


def count_words(body):
    """Words of a body as export_prose.py counts them: log tags and scene breaks are not words."""
    chunks = [chunk for chunk in re.split(r'\n{2,}', body.strip('\n')) if chunk.strip()]
    return sum(len(chunk.split()) for chunk in chunks if chunk != '***' and chunk not in LOG_TAGS)


def read_target(path):
    """Returns the Target of one section file; stops when its front matter does not fit."""
    text = path.read_text(encoding='utf-8')
    lines = text.split('\n')
    if lines[0] != '---' or '---' not in lines[1:]:
        die(f'{path.name}: no front matter')
    end = lines.index('---', 1)
    publish = [i for i in range(1, end) if lines[i].startswith('publishDate:')]
    orders = [ORDER_RE.match(lines[i]) for i in range(1, end)]
    orders = [match for match in orders if match]
    if len(publish) != 1 or not PUBLISH_RE.match(lines[publish[0]]):
        die(f'{path.name}: needs exactly one line of the form "publishDate: <timestamp>"')
    if len(orders) != 1:
        die(f'{path.name}: needs exactly one "order: <number>" line')
    return Target(path, int(orders[0].group(1)), count_words('\n'.join(lines[end + 1:])),
                  lines, publish[0])


def release_days(words):
    """Returns the day offset of each section, given the words of the sections in reading order."""
    days, total = [], 0
    for index, count in enumerate(words):
        last = days[-1] if days else 0
        if total < BATCH_WORDS:
            day = index // BATCH_PER_DAY
        elif total < RAMP_WORDS:
            day = last + RAMP_STEP
        elif last + MIDDLE_STEP < MIDDLE_DAYS:
            day = last + MIDDLE_STEP
        else:
            day = MIDDLE_DAYS if last < MIDDLE_DAYS else last + WEEK
        days.append(day)
        total += count
    return days


def stamp_of(first, day, clock, zone):
    """The ISO timestamp, with the zone's offset on that date, of day offsets after first."""
    return datetime.combine(first + timedelta(days=day), clock, tzinfo=zone).isoformat()


def lock_volume(source):
    """Returns the open lock file of the volume folder; stops when another run holds it."""
    name = hashlib.sha256(str(source).encode()).hexdigest()
    handle = open(Path(tempfile.gettempdir()) / f'set_release_dates-{name}.lock', 'w')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        handle.close()
        if error.errno in (errno.EACCES, errno.EAGAIN):
            die(f'another run is changing {source}')
        raise
    return handle


def parse_args():
    """Returns the arguments with first as a date, clock as a time and zone as a ZoneInfo."""
    parser = argparse.ArgumentParser(
        description='Set the publishDate of every section of a volume to the public schedule.')
    parser.add_argument('-v', '--volume', type=int, required=True, help='volume number, 1 or more')
    parser.add_argument('-r', '--release', required=True, metavar='DATE',
                        help='first release date, YYYY-MM-DD')
    parser.add_argument('-T', '--time', default='09:00', help='release time, HH:MM (default 09:00)')
    parser.add_argument('-z', '--zone', default='America/Los_Angeles',
                        help='IANA zone of the release time')
    parser.add_argument('-n', '--dry-run', action='store_true',
                        help='check everything, write nothing')
    args = parser.parse_args()
    if args.volume < 1:
        die('--volume must be 1 or more')
    try:
        args.first = date.fromisoformat(args.release)
        args.clock = time.fromisoformat(args.time)
        args.zone = ZoneInfo(args.zone)
    except (ValueError, ZoneInfoNotFoundError) as error:
        die(f'invalid --release, --time or --zone: {error}')
    return args


def write_all(changes):
    """Writes every (target, new line) pair; on a failure restores the files already written."""
    done = []
    try:
        for target, line in changes:
            lines = list(target.lines)
            lines[target.index] = line
            temp = target.path.with_name(target.path.name + '.tmp')
            temp.write_text('\n'.join(lines), encoding='utf-8')
            os.replace(temp, target.path)
            done.append(target)
    except OSError as error:
        for target in done:
            target.path.write_text('\n'.join(target.lines), encoding='utf-8')
        die(f'write failed, files restored: {error}')


def main():
    """Sets the dates and returns 0; a refusal exits through die() instead."""
    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        die('run as a normal user, not root')
    args = parse_args()
    source = SITE / 'src' / 'prose' / f'volume-{args.volume}'
    if not source.is_dir():
        die(f'{source} is not a directory')
    targets = sorted((read_target(path) for path in source.glob('*.md')),
                     key=lambda target: target.order)
    if not targets:
        die(f'{source} holds no .md files')
    orders = [target.order for target in targets]
    if orders != list(range(1, len(orders) + 1)):
        die(f'order values {orders} are not 1 to {len(orders)}')
    days = release_days([target.words for target in targets])
    changes, unchanged = [], 0
    for target, day in zip(targets, days):
        new = 'publishDate: ' + stamp_of(args.first, day, args.clock, args.zone)
        old = target.lines[target.index]
        if old == new:
            unchanged += 1
            print(f'unchanged  {target.order:>2}  {target.path.name}  {new[13:]}')
            continue
        changes.append((target, new))
        print(f'{"would set" if args.dry_run else "set"}  {target.order:>2}  '
              f'{target.path.name}  {old[13:]} -> {new[13:]}')
    print(f'{len(targets)} sections: {len(changes)} to change, {unchanged} unchanged; '
          f'the last releases {stamp_of(args.first, days[-1], args.clock, args.zone)}')
    if args.dry_run or not changes:
        return 0
    lock = lock_volume(source)
    try:
        write_all(changes)
    finally:
        lock.close()
    print(f'{len(changes)} files written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
