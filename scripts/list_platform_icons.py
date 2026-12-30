#!/usr/bin/env python3
# Lists the icon file of each platform in src/config/platform_icons.ts, which the site reads.
#
#   scripts/list_platform_icons.py [-n]
#
# The files are saved by hand from each platform's brand kit under public/app/img as
# platform-<key>.<extension>, and as platform-<key>-white.<extension> for a white version drawn
# on a dark background. The script rewrites platform_icons.ts from the files present: the
# PLATFORM_ICONS table lists the first, the PLATFORM_ICONS_WHITE table the second. Nothing is
# downloaded. A key with two files of one kind uses the first by name and is reported. -n reports
# the files found and writes nothing. Refuses root.
import argparse
import os
import re
import sys
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit(f'ERROR: Python 3.9+ required (current: {sys.version.split()[0]})')

SITE = Path(__file__).resolve().parent.parent
IMAGE_DIR = SITE / 'public' / 'app' / 'img'
CONFIG = SITE / 'src' / 'config' / 'platform_icons.ts'
URL_PREFIX = '/app/img/'
NAME = re.compile(r'^platform-([a-z0-9]+)(-white)?\.(?:svg|png|ico|jpg|webp|gif)$')


def die(message):
    """Prints message to stderr as a refusal and exits with status 1."""
    print('REFUSED: ' + message, file=sys.stderr)
    sys.exit(1)


def find_icons():
    """Returns (default, white), each a {key: file name} of the first file by name for the key."""
    default, white = {}, {}
    for path in sorted(IMAGE_DIR.iterdir()):
        found = NAME.match(path.name)
        if not found:
            continue
        table = white if found.group(2) else default
        if found.group(1) in table:
            print(f'DUPLICATE {path.name}: {table[found.group(1)]} is used')
            continue
        table[found.group(1)] = path.name
    return default, white


def table_text(name, icons):
    """The TypeScript text of one icon table."""
    lines = ''.join(f"  {key}: '{URL_PREFIX}{icons[key]}',\n" for key in sorted(icons))
    return f'export const {name}: Readonly<Record<string, string>> = {{\n{lines}}};\n'


def main():
    """Lists the icon files and rewrites platform_icons.ts; returns 0."""
    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        die('run as a normal user, not root')
    parser = argparse.ArgumentParser(description='List the icon file of each platform for the site.')
    parser.add_argument('-n', '--dry-run', action='store_true',
                        help='report the files found, write nothing')
    args = parser.parse_args()
    if not IMAGE_DIR.is_dir():
        die(f'{IMAGE_DIR} is not a directory')
    default, white = find_icons()
    for key in sorted(set(default) | set(white)):
        print(f'{key}: {default.get(key, "-")} / {white.get(key, "-")}')
    if args.dry_run:
        print(f'[DRY RUN] Would list {len(default)} icons and {len(white)} white icons')
        return 0
    text = ('// The icon files saved for each platform under public/app/img, written by\n'
            '// scripts/list_platform_icons.sh. PLATFORM_ICONS lists platform-<key> files and\n'
            '// PLATFORM_ICONS_WHITE lists platform-<key>-white files, drawn on a dark background.\n'
            '// A platform without a file has no entry.\n'
            + table_text('PLATFORM_ICONS', default) + '\n'
            + table_text('PLATFORM_ICONS_WHITE', white))
    CONFIG.write_text(text, encoding='utf-8')
    print(f'{len(default)} icons and {len(white)} white icons listed in {CONFIG.relative_to(SITE)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
