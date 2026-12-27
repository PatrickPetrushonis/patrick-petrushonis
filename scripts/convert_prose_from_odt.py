#!/usr/bin/env python3
# Converts a manuscript (.odt) into one Markdown file per prologue, chapter, interlude and
# epilogue for the `prose` content collection, one volume per run, each dated for release.
#
#   scripts/convert_prose_from_odt.py MANUSCRIPT.odt -v 1 -r 2027-01-01 -t 18
#
#   -v N           volume number, 1 or more (required)
#   -r YYYY-MM-DD  release date of the first section (required)
#   -t N           sections that release together with the first (default 1)
#   -T HH:MM       release time (default 09:00)
#   -z ZONE        IANA zone of the time (default America/Los_Angeles)
#   -d DIR         output directory (default src/prose/volume-N)
#   -H STYLE       style of a section heading (default Heading_20_2)
#   -B STYLE       style of the back-matter heading (default Heading_20_1)
#   -L STYLE       style of a log paragraph (default normal)
#   -f             write into a destination that has entries
#   -n             check everything and write nothing
#
# MANUSCRIPT is a path, a file:// URL, or an smb:// URL of a share that is mounted in Files (read
# through /run/user/<uid>/gvfs/). A URL is percent-decoded; a path is taken as typed.
#
# The files go to src/prose/volume-<N>/ of this repository unless -d names a directory. The
# first -t sections (in reading order) release on -r at -T in -z; every later section releases on
# the next Friday after the one before. A heading is `Prologue`, `Chapter <N> - <title> (<POV>)`
# with an upper-case point of view, `Interlude - <title>` or `Epilogue - <title>`; chapters count
# up from 1. A table whose text is `Act I`, `Act II` or `Act III` starts an act. Paragraphs in the
# log style become the body of an interlude or epilogue inside `<div class="prose__log">`; every
# other paragraph is prose. Material before the first heading and the one back-matter heading
# after the last section are left out. The words of each written paragraph must equal the words
# of its source paragraph.
#
# Refuses root, a missing `kind` field in content.config.ts, an existing destination with entries
# unless -f is given (-n compares against them instead), a manuscript that is not a readable
# .odt, a second run against the same destination, and any section that does not parse; writes
# nothing unless every check passes. With -f a file that matches its section is left as it is, a
# file that differs is replaced after a typed `yes`, and an entry with no section is left alone
# and listed. A failed or interrupted write removes the new files and restores the replaced ones.
import sys

if sys.version_info < (3, 9):
    sys.exit(f'ERROR: Python 3.9+ required (current: {sys.version.split()[0]})')

import argparse
import errno
import fcntl
import hashlib
import json
import os
import re
import tempfile
import zipfile
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import NamedTuple, Optional
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SITE = Path(__file__).resolve().parent.parent
NS = {
    'office': 'urn:oasis:names:tc:opendocument:xmlns:office:1.0',
    'text': 'urn:oasis:names:tc:opendocument:xmlns:text:1.0',
    'style': 'urn:oasis:names:tc:opendocument:xmlns:style:1.0',
    'fo': 'urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0',
    'draw': 'urn:oasis:names:tc:opendocument:xmlns:drawing:1.0',
    'table': 'urn:oasis:names:tc:opendocument:xmlns:table:1.0',
}
LOG_KINDS = ('interlude', 'epilogue')
CHAPTER_RE = re.compile(r"^Chapter (\d+) - (.+?) \(([A-Z][A-Z .'-]*)\)$")
URL_RE = re.compile(r'^([A-Za-z][A-Za-z0-9+.-]*)://')
LEAD_RE = re.compile(r'^(#{1,6}(?:\s|$)|>|[-+](?:\s|$)|\d+[.)](?:\s|$)|-{2,}$|={2,}$|~{3}|`{3})')
LOCK_DIR = Path(tempfile.gettempdir())
STATE_NOTES = {
    'new': '',
    'same': ', same as the file there',
    'differs': ', differs from the file there',
    'unreadable': ', cannot be read as UTF-8 text',
    'not a file': ', is not a regular file',
}


class Loaded(NamedTuple):
    """The parsed manuscript: the content tree and the style table."""
    content: ET.Element
    defs: dict


class Document(NamedTuple):
    """The paragraph and heading elements in order, and (block index, act number) per act table."""
    blocks: list
    acts: list


class Heading(NamedTuple):
    """A parsed section heading; chapter and pov are None outside a chapter."""
    kind: str
    title: str
    chapter: Optional[int]
    pov: Optional[str]


class Section(NamedTuple):
    """One output file: its place in the volume and the source blocks of its body."""
    order: int
    kind: str
    title: str
    chapter: Optional[int]
    pov: Optional[str]
    act: Optional[int]
    body: list
    name: str


class Rendered(NamedTuple):
    """A section's Markdown body, the word count of its source and the misplaced paragraphs."""
    body: str
    words: int
    misplaced: list


class Result(NamedTuple):
    """A section with the full text of its file and the word count of its source."""
    section: Section
    text: str
    words: int


class Outcome(NamedTuple):
    """What a write did: the files created, {file: old text} replaced, and the count unchanged."""
    created: list
    replaced: dict
    kept: int


def q(prefix, name):
    """Returns the Clark-notation tag name of `name` in the namespace `prefix`."""
    return '{' + NS[prefix] + '}' + name


def die(message):
    """Prints `REFUSED: ` and the message to stderr and exits with status 1."""
    print('REFUSED: ' + message, file=sys.stderr)
    sys.exit(1)


def plain(element):
    """Returns the element's text with spaces, tabs and line breaks expanded; notes are left out."""
    parts = []

    def walk(node):
        if node.text:
            parts.append(node.text)
        for child in node:
            if child.tag == q('text', 's'):
                parts.append(' ' * int(child.get(q('text', 'c'), '1')))
            elif child.tag == q('text', 'tab'):
                parts.append('\t')
            elif child.tag == q('text', 'line-break'):
                parts.append('\n')
            elif child.tag != q('text', 'note'):
                walk(child)
            if child.tail:
                parts.append(child.tail)
    walk(element)
    return ''.join(parts)


def load(odt):
    """Returns Loaded for the .odt; stops when the file is not a readable .odt.

    defs maps a style name to its parent style name and its italic setting (True, False, or None
    when the style does not set one).
    """
    try:
        with zipfile.ZipFile(odt) as archive:
            content = ET.fromstring(archive.read('content.xml'))
            styles = ET.fromstring(archive.read('styles.xml'))
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError) as error:
        die(f'{odt} is not a readable .odt: {error!r}')
    defs = {}
    for tree in (content, styles):
        for style in tree.iter(q('style', 'style')):
            props = style.find(q('style', 'text-properties'))
            italic = None
            if props is not None and props.get(q('fo', 'font-style')) is not None:
                italic = props.get(q('fo', 'font-style')) == 'italic'
            defs[style.get(q('style', 'name'))] = {
                'parent': style.get(q('style', 'parent-style-name')), 'italic': italic}
    return Loaded(content, defs)


def chain(defs, name):
    """Returns the style name followed by its parents, at most 12 names, without repeats."""
    found = []
    while name and name not in found and len(found) < 12:
        found.append(name)
        name = defs.get(name, {}).get('parent')
    return found


def is_italic(defs, name):
    """Returns True when the nearest style in the chain that sets italics sets it on; else False."""
    for item in chain(defs, name):
        value = defs.get(item, {}).get('italic')
        if value is not None:
            return value
    return False


def split_document(content):
    """Returns Document: the heading and paragraph elements, and the act tables by position."""
    body = content.find(q('office', 'body')).find(q('office', 'text'))
    blocks, acts = [], []

    def collect(node):
        for child in node:
            if child.tag in (q('text', 'h'), q('text', 'p')):
                blocks.append(child)
            elif child.tag in (q('text', 'section'), q('text', 'list'), q('text', 'list-item')):
                collect(child)
            elif child.tag == q('table', 'table'):
                label = ' '.join(plain(cell).strip() for cell in child.iter(q('table', 'table-cell')))
                match = re.fullmatch(r'Act (I{1,3})', label.strip())
                if match:
                    acts.append((len(blocks), len(match.group(1))))
    collect(body)
    return Document(blocks, acts)


def escape_text(text):
    """Returns the text with the characters Markdown or HTML would read as markup escaped."""
    text = text.replace('\\', '\\\\').replace('*', '\\*').replace('_', '\\_').replace('`', '\\`')
    text = text.replace('[', '\\[').replace(']', '\\]').replace('<', '&lt;')
    return re.sub(r'&(?!(?:#\d+|#x[0-9a-fA-F]+|\w+);)', '&amp;', text)


def runs_of(paragraph, defs):
    """Returns the paragraph as merged (text, italic) runs; a link, frame or note stops the run."""
    out = []

    def walk(node, italic):
        if node.text:
            out.append((node.text, italic))
        for child in node:
            tag = child.tag
            if tag == q('text', 'span'):
                walk(child, italic or is_italic(defs, child.get(q('text', 'style-name'))))
            elif tag == q('text', 's'):
                out.append((' ' * int(child.get(q('text', 'c'), '1')), italic))
            elif tag == q('text', 'tab'):
                out.append((' ', italic))
            elif tag == q('text', 'line-break'):
                out.append(('\n', italic))
            elif tag in (q('text', 'a'), q('draw', 'frame'), q('text', 'note')):
                die(f'unexpected {tag.split("}")[1]} inside a section: {plain(paragraph)[:60]!r}')
            else:
                walk(child, italic)
            if child.tail:
                out.append((child.tail, italic))
    walk(paragraph, is_italic(defs, paragraph.get(q('text', 'style-name'))))
    merged = []
    for text, italic in out:
        if merged and merged[-1][1] == italic:
            merged[-1] = (merged[-1][0] + text, italic)
        else:
            merged.append((text, italic))
    return merged


def render(paragraph, defs):
    """Returns the paragraph as one line of Markdown, or '' when it holds only blanks; stops on a
    line break inside it."""
    merged = runs_of(paragraph, defs)
    while merged and not merged[0][0].strip():
        merged.pop(0)
    while merged and not merged[-1][0].strip():
        merged.pop()
    if not merged:
        return ''
    merged[0] = (merged[0][0].lstrip(), merged[0][1])
    merged[-1] = (merged[-1][0].rstrip(), merged[-1][1])
    if '\n' in ''.join(text for text, _ in merged):
        die(f'a line break inside a paragraph: {plain(paragraph)[:60]!r}')
    pieces = []
    for number, (text, italic) in enumerate(merged):
        text = escape_text(text)
        if number == 0:
            text = LEAD_RE.sub(guard_lead, text, count=1)
        if italic:
            core = text.strip(' ')
            if core:
                lead = text[:len(text) - len(text.lstrip(' '))]
                trail = text[len(text.rstrip(' ')):]
                text = f'{lead}*{core}*{trail}'
        pieces.append(text)
    return re.sub(r' {2,}', ' ', ''.join(pieces))


def unmark(text):
    """Returns the text without the escapes and italic marks `render` adds, for the word count."""
    text = re.sub(r'\\(.)', r'\1', text).replace('*', '')
    return text.replace('&lt;', '<').replace('&amp;', '&')


def guard_lead(match):
    """Replacement function for LEAD_RE: escapes a leading token Markdown would read as a block."""
    token = match.group(0)
    digits = re.match(r'(\d+)([.)])', token)
    if digits:
        return digits.group(1) + '\\' + token[len(digits.group(1)):]
    return '\\' + token


def parse_heading(text):
    """Returns the Heading of a section heading's text; stops when it matches no section form."""
    text = text.strip()
    if text == 'Prologue':
        return Heading('prologue', text, None, None)
    match = CHAPTER_RE.match(text)
    if match:
        return Heading('chapter', match.group(2), int(match.group(1)), match.group(3))
    match = re.match(r'^(Interlude|Epilogue) - (.+)$', text)
    if match:
        return Heading(match.group(1).lower(), match.group(2), None, None)
    die(f'a heading matches no section form: {text!r}')


def file_name(kind, number, count):
    """The file name of a section: prologue.md, chapter-NN.md, interlude-NN.md, epilogue.md."""
    if kind in ('prologue', 'epilogue'):
        return f'{kind}.md'
    return f'{kind}-{number if kind == "chapter" else count:02d}.md'


def release_stamp(order, args):
    """The ISO timestamp, with the zone's offset on that date, for the section at this order."""
    day = args.first_release + timedelta(days=7 * max(0, order - args.together))
    return datetime.combine(day, args.time, tzinfo=args.zone).isoformat()


def gvfs_share_dir(host, share):
    """The GVFS directory of the mounted smb share with this server and share name."""
    root = Path(f'/run/user/{os.getuid()}/gvfs')
    try:
        mounts = sorted(root.iterdir())
    except OSError as error:
        die(f'smb:// locations need {root}, which cannot be read: {error}')
    found = []
    for mount in mounts:
        if not mount.name.startswith('smb-share:'):
            continue
        fields = dict(part.split('=', 1) for part in mount.name[len('smb-share:'):].split(',')
                      if '=' in part)
        if (fields.get('server', '').lower() == host.lower()
                and fields.get('share', '').lower() == share.lower()):
            found.append(mount)
    if not found:
        die(f'smb://{host}/{share} is not mounted: open it in Files (Other Locations), '
            'then run again')
    if len(found) > 1:
        die(f'smb://{host}/{share} is mounted {len(found)} times under {root}; '
            'pass the path instead')
    return found[0]


def resolve_source(argument):
    """The local path of the MANUSCRIPT argument: a path, a file:// URL or an smb:// URL."""
    match = URL_RE.match(argument)
    if not match:
        return Path(argument).expanduser().resolve()
    scheme = match.group(1).lower()
    parts = urlsplit(argument)
    path = unquote(parts.path)
    if scheme == 'file' and parts.netloc in ('', 'localhost'):
        return Path(path).resolve()
    if scheme == 'smb' and parts.hostname:
        share, _, rest = path.lstrip('/').partition('/')
        if not share:
            die(f'{argument!r} names no share')
        return (gvfs_share_dir(parts.hostname, share) / rest).resolve()
    die(f'unsupported location {argument!r}: use a path, a file:// URL or an smb:// URL')


def parse_args():
    """Returns the parsed arguments: first_release is a date, time a time, zone a ZoneInfo, source
    and dest are resolved paths and given is the manuscript argument as typed. Stops on a value
    that does not parse."""
    parser = argparse.ArgumentParser(
        description='Convert a manuscript .odt into dated Markdown files for the prose collection.')
    parser.add_argument('source', metavar='MANUSCRIPT',
                        help='the .odt manuscript: a path, a file:// URL, or an smb:// URL '
                             'of a share mounted in Files')
    parser.add_argument('-v', dest='volume', type=int, required=True, metavar='N',
                        help='volume number, 1 or more')
    parser.add_argument('-r', dest='first_release', required=True, metavar='YYYY-MM-DD',
                        help='release date of the first section')
    parser.add_argument('-t', dest='together', type=int, default=1, metavar='N',
                        help='sections that release together with the first (default 1)')
    parser.add_argument('-T', dest='time', default='09:00', metavar='HH:MM',
                        help='release time (default 09:00)')
    parser.add_argument('-z', dest='zone', default='America/Los_Angeles', metavar='ZONE',
                        help='IANA zone of the time')
    parser.add_argument('-d', dest='dest', type=Path, metavar='DIR',
                        help='output directory (default src/prose/volume-N)')
    parser.add_argument('-H', dest='heading_style', default='Heading_20_2', metavar='STYLE',
                        help='style of a section heading (default Heading_20_2)')
    parser.add_argument('-B', dest='back_matter_style', default='Heading_20_1', metavar='STYLE',
                        help='style of the back-matter heading (default Heading_20_1)')
    parser.add_argument('-L', dest='log_style', default='normal', metavar='STYLE',
                        help='style of a log paragraph (default normal)')
    parser.add_argument('-f', dest='force', action='store_true',
                        help='write into a destination that has entries: replace the files that '
                             'differ after a typed yes, keep the ones that match, leave the rest '
                             'alone')
    parser.add_argument('-n', dest='dry_run', action='store_true',
                        help='check everything, write nothing')
    args = parser.parse_args()
    if args.volume < 1 or args.together < 1:
        die('-v and -t must be 1 or more')
    try:
        args.first_release = date.fromisoformat(args.first_release)
        args.time = time.fromisoformat(args.time)
        args.zone = ZoneInfo(args.zone)
    except (ValueError, ZoneInfoNotFoundError) as error:
        die(f'invalid -r, -T or -z: {error}')
    args.given = args.source
    args.source = resolve_source(args.source)
    args.dest = (args.dest.expanduser().resolve() if args.dest
                 else SITE / 'src' / 'prose' / f'volume-{args.volume}')
    return args


def build_sections(blocks, acts, defs, args):
    """Splits the blocks into sections and checks their order; returns a list of Section."""
    heads = [i for i, b in enumerate(blocks)
             if args.heading_style in chain(defs, b.get(q('text', 'style-name'), ''))]
    backs = [i for i, b in enumerate(blocks)
             if args.back_matter_style in chain(defs, b.get(q('text', 'style-name'), ''))]
    if not heads:
        die(f'no heading in style {args.heading_style} found')
    if len(backs) > 1 or (backs and backs[0] < heads[-1]):
        die(f'back-matter headings found at {backs}, expected at most one after the last section')
    if [n for _, n in acts] != list(range(1, len(acts) + 1)) or len(acts) > 3:
        die(f'act tables found as {acts}, expected Act I, II and III in order')
    sections, interludes, chapter_expected = [], 0, 1
    for number, start in enumerate(heads):
        end = heads[number + 1] if number + 1 < len(heads) else (backs[0] if backs else len(blocks))
        cut = [p for p, _ in acts if start < p < end]
        if cut:
            end = min(cut)
        heading = parse_heading(plain(blocks[start]))
        if heading.kind == 'chapter':
            if heading.chapter != chapter_expected:
                die(f'chapter {heading.chapter} found where {chapter_expected} was expected')
            chapter_expected += 1
        if heading.kind == 'interlude':
            interludes += 1
        act = [n for p, n in acts if p <= start]
        sections.append(Section(
            order=number + 1, kind=heading.kind, title=heading.title, chapter=heading.chapter,
            pov=heading.pov, act=act[-1] if act else None, body=blocks[start + 1:end],
            name=file_name(heading.kind, heading.chapter, interludes)))
    return sections


def render_section(section, defs, args):
    """Returns Rendered for the section and checks every paragraph's words against its source."""
    texts = [plain(b) for b in section.body]
    words = sum(len(t.split()) for t in texts)
    is_log = section.kind in LOG_KINDS
    paragraphs, scene_breaks, misplaced = [], 0, []
    for block, text in zip(section.body, texts):
        if not text.strip():
            continue
        logged = args.log_style in chain(defs, block.get(q('text', 'style-name'), ''))
        if logged != is_log:
            misplaced.append(f'{section.name}: {text.strip()[:50]!r}')
        if text.strip() == '***':
            paragraphs.append('***')
            scene_breaks += 1
            continue
        rendered = render(block, defs)
        if len(unmark(rendered).split()) != len(text.split()):
            die(f'{section.name}: a paragraph has {len(unmark(rendered).split())} words written, '
                f'{len(text.split())} in the source: {text.strip()[:80]!r}')
        paragraphs.append(rendered)
    written = sum(len(unmark(item).split()) for item in paragraphs if item != '***')
    if written != words - scene_breaks:
        die(f'{section.name}: {written} words written, {words - scene_breaks} in the source')
    if is_log:
        paragraphs = ['<div class="prose__log">'] + paragraphs + ['</div>']
    return Rendered('\n\n'.join(paragraphs) + '\n', words, misplaced)


def front_matter(section, args):
    """Returns the front matter block of the section's file, ending in a blank line."""
    head = ['---', f'volume: {args.volume}', f'order: {section.order}', f'kind: {section.kind}']
    if section.act:
        head.append(f'act: {section.act}')
    if section.chapter:
        head.append(f'chapterNumber: {section.chapter}')
    if section.pov:
        head.append(f'pov: {section.pov}')
    head += [f'title: {json.dumps(section.title, ensure_ascii=False)}',
             f'publishDate: {release_stamp(section.order, args)}', '---', '']
    return '\n'.join(head) + '\n'


def compare_to_disk(target, text):
    """Returns how `target` stands against `text`: 'new' (absent), 'same', 'differs', 'unreadable'
    (cannot be read as UTF-8 text) or 'not a file' (a symlink or a directory)."""
    if target.is_symlink() or (target.exists() and not target.is_file()):
        return 'not a file'
    if not target.exists():
        return 'new'
    try:
        current = target.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return 'unreadable'
    return 'same' if current == text else 'differs'


def take_lock(dest):
    """Takes the non-blocking lock for this destination and returns the open lock file, which the
    caller keeps open for the whole run; a second run against the same destination stops."""
    digest = hashlib.sha256(str(dest).encode()).hexdigest()
    lock_path = LOCK_DIR / f'convert_prose_from_odt_{digest}.lock'
    try:
        handle = open(lock_path, 'w')
    except OSError as error:
        die(f'cannot open the lock file {lock_path}: {error}')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        if error.errno in (errno.EACCES, errno.EAGAIN):
            die(f'another run is already active against {dest}')
        raise
    return handle


def confirm_replacements(names, dest):
    """Lists the files that will be replaced and asks for a typed yes; stops on any other answer,
    including no input."""
    print(f'{len(names)} files in {dest} differ from the manuscript and will be replaced: '
          f'{", ".join(names)}')
    try:
        answer = input("Type 'yes' to continue: ")
    except EOFError:
        answer = ''
    if answer != 'yes':
        die('not confirmed; nothing was written')


def restore(created, replaced):
    """Removes the created files and puts back the replaced text; returns the names it could not."""
    stuck = []
    for target in created:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            stuck.append(target.name)
    for target, old in replaced.items():
        try:
            target.write_text(old, encoding='utf-8')
        except OSError:
            stuck.append(target.name)
    return stuck


def write_results(results, states, args):
    """Writes the files that are new or differ and returns Outcome; writes nothing under -n. A
    failed write or an interrupt removes the new files and restores the replaced ones first."""
    created, replaced, kept = [], {}, 0
    if args.dry_run:
        return Outcome(created, replaced, kept)
    args.dest.mkdir(parents=True, exist_ok=True)
    complete, failure, stuck = False, None, []
    try:
        for result, state in zip(results, states):
            target = args.dest / result.section.name
            if state == 'same':
                kept += 1
                print(f'UNCHANGED {target.name}')
            elif state == 'differs':
                replaced[target] = target.read_text(encoding='utf-8')
                target.write_text(result.text, encoding='utf-8')
                print(f'REPLACED  {target.name}')
            else:
                with open(target, 'x', encoding='utf-8') as handle:
                    created.append(target)
                    handle.write(result.text)
                print(f'WRITTEN   {target.name}')
        complete = True
    except OSError as error:
        failure = error
    finally:
        if not complete:
            stuck = restore(created, replaced)
    if failure is not None:
        note = f'; could not restore {", ".join(stuck)}' if stuck else ''
        die(f'write failed, new files removed and replaced files restored: {failure}{note}')
    return Outcome(created, replaced, kept)


def report_dry_run(results, states, existing, args, total, span):
    """Prints, for each section, the words, the release time and how its file stands on disk."""
    for result, state in zip(results, states):
        print(f'[DRY RUN] {result.section.name}: {result.words} words, '
              f'{release_stamp(result.section.order, args)}{STATE_NOTES[state]}')
    print(f'[DRY RUN] {len(results)} files would be written to {args.dest} ({total} words); {span}')
    if existing:
        print(f'[DRY RUN] {states.count("same")} of {len(results)} match the {len(existing)} '
              'entries already there')
        if not args.force:
            print('[DRY RUN] a real run needs -f while the destination holds entries')


def report_unmatched(existing, results):
    """Lists the entries of the destination that no section writes; they are never touched."""
    names = {result.section.name for result in results}
    extra = [entry.name for entry in existing if entry.name not in names]
    if extra:
        print(f'left alone, no section in the manuscript: {", ".join(extra)}')


def main():
    """Checks the arguments and the manuscript, then reports (-n) or writes the files; returns 0
    on success and stops with REFUSED on any failed check."""
    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        die('run as a normal user, not root')
    args = parse_args()
    if not args.source.is_file():
        die(f'{args.given} is not a file (resolved to {args.source})')
    if args.source.suffix.lower() != '.odt':
        die(f'{args.given} is not an .odt file')
    config = SITE / 'src' / 'content.config.ts'
    if not config.is_file() or 'kind: z.enum' not in config.read_text(encoding='utf-8'):
        die(f'{config} does not define the kind field')
    lock = None if args.dry_run else take_lock(args.dest)  # held until the process exits
    existing = sorted(args.dest.glob('*')) if args.dest.exists() else []
    if existing and not args.dry_run and not args.force:
        die(f'{args.dest} already holds {len(existing)} entries; -f replaces the files that '
            'differ')
    loaded = load(args.source)
    document = split_document(loaded.content)
    sections = build_sections(document.blocks, document.acts, loaded.defs, args)
    results, misplaced = [], []
    for section in sections:
        rendered = render_section(section, loaded.defs, args)
        misplaced += rendered.misplaced
        results.append(Result(section, front_matter(section, args) + rendered.body, rendered.words))
    if misplaced:
        die('log-style paragraphs outside an interlude or the epilogue, or other styles inside one: '
            + '; '.join(misplaced[:5]))
    states = [compare_to_disk(args.dest / r.section.name, r.text) for r in results]
    total = sum(r.words for r in results)
    span = f'{release_stamp(1, args)} to {release_stamp(len(results), args)}'
    if args.dry_run:
        report_dry_run(results, states, existing, args, total, span)
        report_unmatched(existing, results)
        return 0
    blocked = [r.section.name for r, state in zip(results, states)
               if state in ('unreadable', 'not a file')]
    if blocked:
        die(f'cannot replace {", ".join(blocked)}: unreadable or not a regular file')
    differing = [r.section.name for r, state in zip(results, states) if state == 'differs']
    if differing:
        confirm_replacements(differing, args.dest)
    outcome = write_results(results, states, args)
    print(f'{len(outcome.created)} files written, {len(outcome.replaced)} replaced, '
          f'{outcome.kept} unchanged in {args.dest} ({total} words); {span}')
    report_unmatched(existing, results)
    return 0


if __name__ == '__main__':
    sys.exit(main())
