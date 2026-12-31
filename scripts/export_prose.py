#!/usr/bin/env python3
# Exports the published-order chapters of one volume as paste-ready HTML for Royal Road, Patreon
# and Ream, plus a schedule table for each, without changing anything under src/.
#
#   scripts/export_prose.py -v 1
#
# Reads src/prose/volume-<N>/*.md and writes, to exports/volume-<N>/ of this repository unless
# --dest names a directory: one <file name>.html per section (a page whose body holds only the
# paragraphs, `<em>` for italics and `<hr />` for a scene break, so the rendered page copies into
# the editor's Chapter Content field) and one schedule table for each --platform: schedule.md
# (Royal Road: the Title field, release time in --zone, word count and file of each section
# in reading order), schedule_patreon.md (the same plus access and act for Patreon) and
# schedule_ream.md (Ream releases queued chapters on a schedule, so it lists the sections that
# share a release and a suggested schedule). The publishDate of a section is its public release,
# the time on the website and Royal Road. Patreon and Ream release the paid track: every section
# up to the last one of act 1 at the first release time, then one section a week from a week after
# it, which keeps each later section at least as early as its public release; the script stops
# when a section would be released later. The Title field is the heading the site
# shows, written as chapterHeading in src/lib/prose.js writes it. Paragraphs of an interlude or
# epilogue log come out as plain paragraphs: the log styling is a site class.
# Refuses root, a destination inside this repository that is not under an ignored exports/,
# existing destination files without -f, a destination another run is writing, and any file whose
# front matter, Markdown or words do not parse and match; writes nothing unless every section
# passes.
import argparse
import errno
import fcntl
import hashlib
import html
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta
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
PLATFORMS = ('royalroad', 'patreon', 'ream')
SCHEDULE_FILES = {
    'royalroad': 'schedule.md',
    'patreon': 'schedule_patreon.md',
    'ream': 'schedule_ream.md',
}
STAMP = '%a %Y-%m-%d %H:%M %Z'
RR_MIN_CHARS = 500  # Royal Road's minimum chapter length, Royal Road Knowledge Base article 83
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
    chars: int
    act: int
    public: datetime
    paid: Optional[datetime] = None


def die(message):
    """Prints message to stderr as a refusal and exits with status 1."""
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
    """Returns fields[key] as an int; stops with a message when it is not a whole number."""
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
    """Returns (HTML paragraphs, word count, has log, character count of the text without tags);
    checks every paragraph's words."""
    chunks = [chunk for chunk in re.split(r'\n{2,}', body.strip('\n')) if chunk.strip()]
    paragraphs, words, chars, in_log, has_log = [], 0, 0, False, False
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
            chars += len(plain)
            paragraphs.append(f'<p>{rendered}</p>')
    if in_log:
        die(f'{name}: a log is not closed')
    return paragraphs, words, has_log, chars


def paid_releases(sections):
    """The paid release time of each section, in reading order: the first release time up to the
    last section of act 1, then one a week at the same clock time. Without an act 1 section the
    paid time is the public time. Stops when a paid time falls after the public time."""
    head = max((section.order for section in sections if section.act == 1), default=0)
    first = sections[0].release
    paid = []
    for section in sections:
        if head == 0:
            stamp = section.release
        elif section.order <= head:
            stamp = first
        else:
            day = first.date() + timedelta(days=7 * (section.order - head))
            stamp = datetime.combine(day, first.time(), tzinfo=first.tzinfo)
        if stamp > section.release:
            die(f'{section.name}: the paid release {stamp.strftime(STAMP)} is after the public '
                f'release {section.release.strftime(STAMP)}')
        paid.append(stamp)
    return paid


def on_paid_track(sections):
    """The sections with the paid time as their release, which the Patreon and Ream schedules show."""
    return [section._replace(release=section.paid) for section in sections]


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
        paragraphs, words, has_log, chars = render_body(path.name, body)
        release = release_of(path.name, fields['publishDate'], zone)
        sections.append(Section(
            path.stem, volume, to_int(path.name, fields, 'order'), fields['kind'],
            heading_of(path.name, fields), release, paragraphs, words, has_log, chars,
            to_int(path.name, fields, 'act') if 'act' in fields else 0, release))
    sections.sort(key=lambda section: section.order)
    orders = [section.order for section in sections]
    if orders != list(range(1, len(orders) + 1)):
        die(f'order values {orders} are not 1 to {len(orders)}')
    return [section._replace(paid=paid) for section, paid in zip(sections, paid_releases(sections))]


def page_of(section):
    """The HTML page of a section: its paragraphs under a head that names the Title field."""
    lines = ['<!doctype html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
             f'<title>{html.escape(section.heading, quote=False)}</title>', '</head>', '<body>']
    return '\n'.join(lines + section.paragraphs + ['</body>', '</html>']) + '\n'


def schedule_rows(sections, title_label, release_label, public_label=None, access=False):
    """The table rows of a schedule: a header and one row per section, in reading order. With
    public_label the table also shows each section's public release; with access it also shows
    whether the post is open to everyone (its release is its public release) or paid, and its
    act."""
    extra = f' {public_label} |' if public_label else ''
    kept = ' Access | Act |' if access else ''
    columns = f'| Order | {title_label} | {release_label} |{extra}{kept} Words | File |'
    rows = [columns, '|---|---|---|' + ('---|' if public_label else '')
            + ('---|---|' if access else '') + '---|---|']
    for section in sections:
        release = section.release.strftime(STAMP)
        extra = f' {section.public.strftime(STAMP)} |' if public_label else ''
        kept = ''
        if access:
            level = 'Public' if section.release == section.public else 'Paid'
            kept = f' {level} | {section.act or "-"} |'
        rows.append(f'| {section.order} | {section.heading} | {release} |{extra}{kept} '
                    f'{section.words} | {section.name}.html |')
    return rows


def short_sections(sections):
    """The names of the sections whose text is under Royal Road's minimum length."""
    return [section.name for section in sections if section.chars < RR_MIN_CHARS]


def schedule_of(sections, volume, zone):
    """The schedule table in Markdown."""
    rows = schedule_rows(sections, 'Title field', 'Release')
    total = sum(section.words for section in sections)
    head = [f'# Royal Road schedule: volume {volume} ({zone.key})', '']
    short = short_sections(sections)
    notes = []
    if short:
        notes = ['', f'Under Royal Road\'s minimum of {RR_MIN_CHARS} characters (text without tags): '
                 + ', '.join(short) + '.']
    return '\n'.join(head + rows + notes + ['', f'{len(sections)} sections, {total} words.']) + '\n'


def patreon_schedule_of(sections, volume, zone):
    """The Patreon schedule table in Markdown: one post per section."""
    rows = schedule_rows(sections, 'Title', 'Publish date', 'Public release', access=True)
    total = sum(section.words for section in sections)
    head = [f'# Patreon schedule: volume {volume} ({zone.key})', '']
    notes = [
        '',
        'Access is Public when the post releases at its public release time and Paid otherwise;',
        'Act names the collection of the post.',
        '',
        'Every post needs a title. Patreon takes the publish date and time in the time zone of',
        'the device that makes the post, so set the device to the zone above or convert the times',
        '(Patreon Help Center, article 115004048046, read 2026-12-28).',
        '',
        f'{len(sections)} posts, {total} words.',
    ]
    return '\n'.join(head + rows + notes) + '\n'


def release_groups(sections):
    """The sections that share one release time, in reading order."""
    groups = []
    for section in sections:
        if groups and groups[-1][0].release == section.release:
            groups[-1].append(section)
        else:
            groups.append([section])
    return groups


def is_weekly(groups):
    """True when every group holds one section and each falls a week after the one before."""
    if any(len(group) != 1 for group in groups):
        return False
    for before, after in zip(groups, groups[1:]):
        first, second = before[0].release, after[0].release
        if (second.date() - first.date()).days != 7 or second.time() != first.time():
            return False
    return True


def ream_plan(groups):
    """The lines that say how to queue and release the sections on Ream."""
    opening, rest = groups[0], groups[1:]
    first, last = opening[0].order, opening[-1].order
    sample = [section for section in opening if section.public == section.release]
    plan = [
        '- Add the sections to the story\'s Content page in reading order (the order of the',
        '  table below); Ream releases queued chapters in that order.',
        f'- Opening release: {len(opening)} section(s), orders {first}-{last}, at '
        f'{opening[0].release.strftime(STAMP)}: Publish Now, or a schedule that releases '
        f'{len(opening)} chapters per release. Publish them within 5 minutes of each other and '
        'Ream sends readers one notification email (Ream help, "How to Publish and Schedule '
        'Chapters on Ream").',
    ]
    if sample and len(sample) < len(opening):
        plan.append(f'- Of these, orders {sample[0].order}-{sample[-1].order} release publicly on '
                    'every platform at the same time: leave them open to everyone as the sample.')
    if rest and is_weekly(rest):
        start = rest[0][0].release
        plan.append(f'- Then one weekly schedule: {start.strftime("%A")} at '
                    f'{start.strftime("%H:%M")}, start {start.strftime("%Y-%m-%d")}, 1 chapter '
                    f'per release, {len(rest)} sections.')
    elif rest:
        plan.append('- The remaining releases are not one section a week at one clock time; make '
                    'one schedule for each run that is.')
    return plan


def ream_notes(groups, zone):
    """The notes under the Ream plan: the scheduler's time rules and what is not known."""
    notes = [
        'Ream releases on a schedule (interval, days, time, start date, chapters per release) and',
        'not per chapter. Its scheduler uses your local time zone and has not observed daylight',
        'saving time since July 2024, so a summer release comes one hour earlier than the time',
        'selected (Ream help, "How to Publish and Schedule Chapters on Ream", read 2026-12-28).',
        'The times here are in ' + zone.key + '.',
    ]
    offsets = {group[0].release.utcoffset() for group in groups}
    if len(offsets) > 1:
        notes.append('These releases cross a daylight-saving change; whether one schedule keeps '
                     'the clock time after it is Unknown, so check the first release after it.')
    backwards = any(after[0].release < before[0].release
                    for before, after in zip(groups, groups[1:]))
    if backwards:
        notes.append('A release comes before an earlier section\'s; Ream releases queued chapters '
                     'in order, so the plan does not hold.')
    notes.append('The Ream help does not say whether a chapter has a title field; the table '
                 'carries the headings the site shows.')
    return notes


def ream_schedule_of(sections, volume, zone):
    """The Ream plan in Markdown: the releases of the volume, since Ream schedules releases."""
    groups = release_groups(sections)
    rows = ['| Release | Sections | Orders | First title | Last title |', '|---|---|---|---|---|']
    for group in groups:
        rows.append(f'| {group[0].release.strftime(STAMP)} | {len(group)} '
                    f'| {group[0].order}-{group[-1].order} | {group[0].heading} '
                    f'| {group[-1].heading} |')
    total = sum(section.words for section in sections)
    head = [f'# Ream schedule: volume {volume} ({zone.key})', '']
    tail = ['', f'{len(sections)} sections in {len(groups)} releases, {total} words.']
    return '\n'.join(head + ream_plan(groups) + [''] + rows + [''] + ream_notes(groups, zone)
                     + tail) + '\n'


SCHEDULES = {
    'royalroad': schedule_of,
    'patreon': patreon_schedule_of,
    'ream': ream_schedule_of,
}


def check_destination(dest):
    """Stops on a destination inside the repository that is not an ignored exports/."""
    root = SITE / 'exports'
    if SITE not in dest.parents and dest != SITE:
        return
    if dest != root and root not in dest.parents:
        die(f'{dest} is inside the repository but not under exports/')
    ignore = SITE / '.gitignore'
    lines = ignore.read_text(encoding='utf-8').split('\n') if ignore.is_file() else []
    if 'exports/' not in (line.strip() for line in lines):
        die('.gitignore has no exports/ line')


def lock_destination(dest):
    """Returns the open lock file of dest; stops when another run holds it. Closing it unlocks."""
    name = hashlib.sha256(str(dest).encode()).hexdigest()
    handle = open(Path(tempfile.gettempdir()) / f'export_prose-{name}.lock', 'w')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        handle.close()
        if error.errno in (errno.EACCES, errno.EAGAIN):
            die(f'another run is writing {dest}')
        raise
    return handle


def parse_args():
    """Returns the arguments with zone as a ZoneInfo and dest as an absolute Path."""
    parser = argparse.ArgumentParser(
        description='Export a volume as paste-ready HTML and a schedule table for each of '
                    'Royal Road, Patreon and Ream.')
    parser.add_argument('-v', '--volume', type=int, required=True, help='volume number, 1 or more')
    parser.add_argument('-z', '--zone', default='America/Los_Angeles',
                        help='IANA zone of the schedule')
    parser.add_argument('-p', '--platform', choices=PLATFORMS + ('all',), default='all',
                        help='which schedule tables to write (default all)')
    parser.add_argument('-d', '--dest', type=Path, metavar='DIR',
                        help='output directory (default exports/volume-N)')
    parser.add_argument('-f', '--force', action='store_true',
                        help='overwrite files already there')
    parser.add_argument('-n', '--dry-run', action='store_true',
                        help='check everything, write nothing')
    args = parser.parse_args()
    if args.volume < 1:
        die('--volume must be 1 or more')
    try:
        args.zone = ZoneInfo(args.zone)
    except (ValueError, ZoneInfoNotFoundError) as error:
        die(f'invalid --zone: {error}')
    args.dest = (args.dest.expanduser().resolve() if args.dest
                 else SITE / 'exports' / f'volume-{args.volume}')
    return args


def main():
    """Exports the volume and returns 0; a refusal exits through die() instead."""
    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        die('run as a normal user, not root')
    args = parse_args()
    source = SITE / 'src' / 'prose' / f'volume-{args.volume}'
    if not source.is_dir():
        die(f'{source} is not a directory')
    check_destination(args.dest)
    sections = read_sections(source, args.volume, args.zone)
    outputs = [(args.dest / f'{section.name}.html', page_of(section)) for section in sections]
    paid = on_paid_track(sections)
    for platform in (PLATFORMS if args.platform == 'all' else (args.platform,)):
        text = SCHEDULES[platform](sections if platform == 'royalroad' else paid,
                                   args.volume, args.zone)
        outputs.append((args.dest / SCHEDULE_FILES[platform], text))
    existing = [path.name for path, _ in outputs if path.exists()]
    if existing and not args.force and not args.dry_run:
        die(f'{args.dest} already holds {len(existing)} of these files; -f overwrites them')
    logged = [section.name for section in sections if section.has_log]
    short = short_sections(sections)
    if args.dry_run:
        for path, _ in outputs:
            print(f'[DRY RUN] Would write: {path}')
        print(f'[DRY RUN] {len(outputs)} files, {len(existing)} already there; '
              f'log paragraphs in: {", ".join(logged) or "none"}; '
              f'under {RR_MIN_CHARS} characters: {", ".join(short) or "none"}')
        return 0
    args.dest.mkdir(parents=True, exist_ok=True)
    mode = 'w' if args.force else 'x'
    written = []
    lock = lock_destination(args.dest)
    try:
        for path, text in outputs:
            with open(path, mode, encoding='utf-8') as handle:
                handle.write(text)
            written.append(path)
    except OSError as error:
        for path in written:
            path.unlink(missing_ok=True)
        die(f'write failed, files removed: {error}')
    finally:
        lock.close()
    print(f'{len(written)} files written to {args.dest}; '
          f'log paragraphs in: {", ".join(logged) or "none"}; '
          f'under {RR_MIN_CHARS} characters: {", ".join(short) or "none"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
