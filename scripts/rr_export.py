#!/usr/bin/env python3
# Exports the published-order chapters of one volume as paste-ready HTML for Royal Road, plus a
# schedule table, without changing anything under src/.
#
#   scripts/rr_export.py --volume 1
#
# Reads src/prose/volume-<N>/*.md and writes, to royalroad/volume-<N>/ of this repository unless
# --dest names a directory: one <file name>.html per section (a page whose body holds only the
# paragraphs, `<em>` for italics and `<hr />` for a scene break, so the rendered page copies into
# the editor's Chapter Content field) and schedule.md (the Title field, release time in --zone,
# word count and file of each section, in reading order). The Title field is the heading the site
# shows, written as chapterHeading in src/lib/prose.js writes it. Paragraphs of an interlude or
# epilogue log come out as plain paragraphs: the log styling is a site class.
# Refuses root, a destination inside this repository that is not under an ignored royalroad/,
# existing destination files without --force, and any file whose front matter, Markdown or words
# do not parse and match; writes nothing unless every section passes.
import argparse
import html
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import List, NamedTuple, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

if sys.version_info < (3, 9):
    sys.exit(f'ERROR: Python 3.9+ required (current: {sys.version.split()[0]})')

SITE = Path(__file__).resolve().parent.parent
KINDS = ('prologue', 'chapter', 'interlude', 'epilogue')
FIELDS = ('volume', 'order', 'kind', 'act', 'chapterNumber', 'pov', 'title', 'publishDate')
REQUIRED = ('volume', 'order', 'kind', 'title', 'publishDate')
LOG_OPEN = '<div class="prose__log">'
LOG_CLOSE = '</div>'
ENTITY_RE = re.compile(r'&(?:#\d+|#x[0-9a-fA-F]+|\w+);')


class Section(NamedTuple):
    name: str
    volume: int
    order: int
    kind: str
    heading: str
    release: datetime
    paragraphs: List[str]
    words: int
    has_log: bool


def die(message):
    print('REFUSED: ' + message, file=sys.stderr)
    sys.exit(1)


def parse_front(name, text):
    """Returns (fields, body) of a file; stops on a missing, unknown or malformed field."""
    lines = text.split('\n')
    if not lines or lines[0] != '---' or '---' not in lines[1:]:
        die(f'{name}: no front matter')
    end = lines.index('---', 1)
    fields = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(': ')
        if not sep or key not in FIELDS or key in fields:
            die(f'{name}: unexpected front matter line {line!r}')
        value = value.strip()
        fields[key] = json.loads(value) if value.startswith('"') else value
    missing = [key for key in REQUIRED if key not in fields]
    if missing:
        die(f'{name}: front matter lacks {missing}')
    return fields, '\n'.join(lines[end + 1:])


def to_int(name, fields, key):
    try:
        return int(fields[key])
    except ValueError:
        die(f'{name}: {key} is not a whole number: {fields[key]!r}')


def heading_of(name, fields):
    """The heading chapterHeading in src/lib/prose.js returns for the same fields."""
    kind, title = fields['kind'], fields['title']
    if kind not in KINDS:
        die(f'{name}: unknown kind {kind!r}')
    if kind == 'prologue':
        return 'Prologue'
    if kind == 'chapter':
        if 'chapterNumber' not in fields:
            die(f'{name}: a chapter lacks chapterNumber')
        pov = f' ({fields["pov"]})' if fields.get('pov') else ''
        return f'Chapter {to_int(name, fields, "chapterNumber")} - {title}{pov}'
    return f'{"Interlude" if kind == "interlude" else "Epilogue"} - {title}'


def release_of(name, value, zone):
    """The release time written in the front matter, shown in zone."""
    try:
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        die(f'{name}: publishDate is not an ISO timestamp: {value!r}')
    if stamp.tzinfo is None:
        die(f'{name}: publishDate has no UTC offset: {value!r}')
    return stamp.astimezone(zone)


def render_inline(name, text):
    """Returns (HTML, plain text) of one Markdown paragraph as the converter writes it."""
    out, plain, italic, index = [], [], False, 0
    while index < len(text):
        char = text[index]
        if char == '\\':
            if index + 1 >= len(text):
                die(f'{name}: a paragraph ends in a backslash: {text[:60]!r}')
            out.append(html.escape(text[index + 1], quote=False))
            plain.append(text[index + 1])
            index += 2
            continue
        if char == '*':
            if text[index + 1:index + 2] == '*':
                die(f'{name}: an empty or bold span: {text[:60]!r}')
            italic = not italic
            out.append('<em>' if italic else '</em>')
            index += 1
            continue
        if char == '<':
            die(f'{name}: a raw tag inside a paragraph: {text[:60]!r}')
        if char == '&':
            match = ENTITY_RE.match(text, index)
            if match:
                out.append(match.group(0))
                plain.append(html.unescape(match.group(0)))
                index = match.end()
                continue
        out.append(html.escape(char, quote=False))
        plain.append(char)
        index += 1
    if italic:
        die(f'{name}: an italic span is not closed: {text[:60]!r}')
    return ''.join(out), ''.join(plain)


def render_body(name, body):
    """Returns (HTML paragraphs, word count, has log); checks every paragraph's words."""
    chunks = [chunk for chunk in re.split(r'\n{2,}', body.strip('\n')) if chunk.strip()]
    paragraphs, words, in_log, has_log = [], 0, False, False
    for chunk in chunks:
        if chunk == LOG_OPEN:
            if in_log:
                die(f'{name}: a log inside a log')
            in_log = has_log = True
        elif chunk == LOG_CLOSE:
            if not in_log:
                die(f'{name}: a closing log tag without an opening one')
            in_log = False
        elif chunk == '***':
            paragraphs.append('<hr />')
        elif '\n' in chunk:
            die(f'{name}: a line break inside a paragraph: {chunk[:60]!r}')
        else:
            rendered, plain = render_inline(name, chunk)
            written = html.unescape(re.sub(r'<[^>]+>', '', rendered)).split()
            if written != plain.split():
                die(f'{name}: the words changed in a paragraph: {chunk[:60]!r}')
            words += len(written)
            paragraphs.append(f'<p>{rendered}</p>')
    if in_log:
        die(f'{name}: a log is not closed')
    return paragraphs, words, has_log


def read_sections(source, volume, zone):
    """Reads every section of the volume in reading order."""
    files = sorted(source.glob('*.md'))
    if not files:
        die(f'{source} holds no .md files')
    sections = []
    for path in files:
        fields, body = parse_front(path.name, path.read_text(encoding='utf-8'))
        if to_int(path.name, fields, 'volume') != volume:
            die(f'{path.name}: volume {fields["volume"]} in a volume {volume} folder')
        paragraphs, words, has_log = render_body(path.name, body)
        sections.append(Section(
            path.stem, volume, to_int(path.name, fields, 'order'), fields['kind'],
            heading_of(path.name, fields), release_of(path.name, fields['publishDate'], zone),
            paragraphs, words, has_log))
    sections.sort(key=lambda section: section.order)
    orders = [section.order for section in sections]
    if orders != list(range(1, len(orders) + 1)):
        die(f'order values {orders} are not 1 to {len(orders)}')
    return sections


def page_of(section):
    """The HTML page of a section: its paragraphs under a head that names the Title field."""
    lines = ['<!doctype html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
             f'<title>{html.escape(section.heading, quote=False)}</title>', '</head>', '<body>']
    return '\n'.join(lines + section.paragraphs + ['</body>', '</html>']) + '\n'


def schedule_of(sections, volume, zone):
    """The schedule table in Markdown."""
    rows = ['| Order | Title field | Release | Words | File |', '|---|---|---|---|---|']
    for section in sections:
        release = section.release.strftime('%a %Y-%m-%d %H:%M %Z')
        rows.append(f'| {section.order} | {section.heading} | {release} | {section.words} '
                    f'| {section.name}.html |')
    total = sum(section.words for section in sections)
    head = [f'# Royal Road schedule: volume {volume} ({zone.key})', '']
    return '\n'.join(head + rows + ['', f'{len(sections)} sections, {total} words.']) + '\n'


def check_destination(dest):
    """Stops on a destination inside the repository that is not an ignored royalroad/."""
    root = SITE / 'royalroad'
    if SITE not in dest.parents and dest != SITE:
        return
    if dest != root and root not in dest.parents:
        die(f'{dest} is inside the repository but not under royalroad/')
    ignore = SITE / '.gitignore'
    lines = ignore.read_text(encoding='utf-8').split('\n') if ignore.is_file() else []
    if 'royalroad/' not in (line.strip() for line in lines):
        die('.gitignore has no royalroad/ line')


def parse_args():
    parser = argparse.ArgumentParser(
        description='Export a volume as paste-ready HTML and a schedule table for Royal Road.')
    parser.add_argument('--volume', type=int, required=True, help='volume number, 1 or more')
    parser.add_argument('--zone', default='America/Los_Angeles', help='IANA zone of the schedule')
    parser.add_argument('--dest', type=Path, metavar='DIR',
                        help='output directory (default royalroad/volume-N)')
    parser.add_argument('--force', action='store_true', help='overwrite files already there')
    parser.add_argument('--dry-run', action='store_true', help='check everything, write nothing')
    args = parser.parse_args()
    if args.volume < 1:
        die('--volume must be 1 or more')
    try:
        args.zone = ZoneInfo(args.zone)
    except (ValueError, ZoneInfoNotFoundError) as error:
        die(f'invalid --zone: {error}')
    args.dest = (args.dest.expanduser().resolve() if args.dest
                 else SITE / 'royalroad' / f'volume-{args.volume}')
    return args


def main():
    if os.geteuid() == 0:
        die('run as a normal user, not root')
    args = parse_args()
    source = SITE / 'src' / 'prose' / f'volume-{args.volume}'
    if not source.is_dir():
        die(f'{source} is not a directory')
    check_destination(args.dest)
    sections = read_sections(source, args.volume, args.zone)
    outputs = [(args.dest / f'{section.name}.html', page_of(section)) for section in sections]
    outputs.append((args.dest / 'schedule.md', schedule_of(sections, args.volume, args.zone)))
    existing = [path.name for path, _ in outputs if path.exists()]
    if existing and not args.force and not args.dry_run:
        die(f'{args.dest} already holds {len(existing)} of these files; --force overwrites them')
    logged = [section.name for section in sections if section.has_log]
    if args.dry_run:
        for path, _ in outputs:
            print(f'[DRY RUN] Would write: {path}')
        print(f'[DRY RUN] {len(outputs)} files, {len(existing)} already there; '
              f'log paragraphs in: {", ".join(logged) or "none"}')
        return 0
    args.dest.mkdir(parents=True, exist_ok=True)
    mode = 'w' if args.force else 'x'
    written = []
    try:
        for path, text in outputs:
            with open(path, mode, encoding='utf-8') as handle:
                handle.write(text)
            written.append(path)
    except OSError as error:
        for path in written:
            path.unlink(missing_ok=True)
        die(f'write failed, files removed: {error}')
    print(f'{len(written)} files written to {args.dest}; '
          f'log paragraphs in: {", ".join(logged) or "none"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
