#!/usr/bin/env python3
# Converts a manuscript (.odt) into one Markdown file per prologue, chapter, interlude and
# epilogue for the `prose` content collection, one volume per run, each dated for release.
#
#   scripts/convert_odt_to_prose.py MANUSCRIPT.odt --volume 1 --first-release 2027-01-01 --together 18
#
# MANUSCRIPT is a path, a file:// URL, or an smb:// URL of a share that is mounted in Files (read
# through /run/user/<uid>/gvfs/). A URL is percent-decoded; a path is taken as typed.
#
#
# The files go to src/prose/volume-<N>/ of this repository unless --dest names a
# directory. The first --together sections (in reading order) release on --first-release at
# --time in --zone; every later section releases on the next Friday after the one before. A
# heading is `Prologue`, `Chapter <N> - <title> (<POV>)` with an upper-case point of view,
# `Interlude - <title>` or `Epilogue - <title>`; chapters count up from 1. A table whose text is
# `Act I`, `Act II` or `Act III` starts an act. Paragraphs in the log style become the body of an
# interlude or epilogue inside `<div class="prose__log">`; every other paragraph is prose.
# Material before the first heading and the one back-matter heading after the last section are
# left out. The words of each written paragraph must equal the words of its source paragraph.
# Refuses root, a missing `kind` field in content.config.ts, an existing destination with
# entries unless --force is given (a dry run compares against them instead), and any section that
# does not parse; writes nothing unless every check passes. With --force a file that matches its
# section is left as it is and a file that differs is replaced; an entry with no section is left
# alone and listed. A failed write removes the new files and restores the replaced ones.
import argparse
import json
import os
import re
import sys
import zipfile
from datetime import date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

if sys.version_info < (3, 9):
    sys.exit(f'ERROR: Python 3.9+ required (current: {sys.version.split()[0]})')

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


def q(prefix, name):
    return '{' + NS[prefix] + '}' + name


def die(message):
    print('REFUSED: ' + message, file=sys.stderr)
    sys.exit(1)


def plain(element):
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
    with zipfile.ZipFile(odt) as archive:
        content = ET.fromstring(archive.read('content.xml'))
        styles = ET.fromstring(archive.read('styles.xml'))
    defs = {}
    for tree in (content, styles):
        for style in tree.iter(q('style', 'style')):
            props = style.find(q('style', 'text-properties'))
            italic = None
            if props is not None and props.get(q('fo', 'font-style')) is not None:
                italic = props.get(q('fo', 'font-style')) == 'italic'
            defs[style.get(q('style', 'name'))] = {
                'parent': style.get(q('style', 'parent-style-name')), 'italic': italic}
    return content, defs


def chain(defs, name):
    found = []
    while name and name not in found and len(found) < 12:
        found.append(name)
        name = defs.get(name, {}).get('parent')
    return found


def is_italic(defs, name):
    for item in chain(defs, name):
        value = defs.get(item, {}).get('italic')
        if value is not None:
            return value
    return False


def split_document(content):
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
    return blocks, acts


def escape_text(text):
    text = text.replace('\\', '\\\\').replace('*', '\\*').replace('_', '\\_').replace('`', '\\`')
    text = text.replace('[', '\\[').replace(']', '\\]').replace('<', '&lt;')
    return re.sub(r'&(?!(?:#\d+|#x[0-9a-fA-F]+|\w+);)', '&amp;', text)


def runs_of(paragraph, defs):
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
    text = re.sub(r'\\(.)', r'\1', text).replace('*', '')
    return text.replace('&lt;', '<').replace('&amp;', '&')


def guard_lead(match):
    token = match.group(0)
    digits = re.match(r'(\d+)([.)])', token)
    if digits:
        return digits.group(1) + '\\' + token[len(digits.group(1)):]
    return '\\' + token


def parse_heading(text):
    """Returns (kind, title, chapter number or None, point of view or None) or stops."""
    text = text.strip()
    if text == 'Prologue':
        return 'prologue', text, None, None
    match = CHAPTER_RE.match(text)
    if match:
        return 'chapter', match.group(2), int(match.group(1)), match.group(3)
    match = re.match(r'^(Interlude|Epilogue) - (.+)$', text)
    if match:
        return match.group(1).lower(), match.group(2), None, None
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
    parser = argparse.ArgumentParser(
        description='Convert a manuscript .odt into dated Markdown files for the prose collection.')
    parser.add_argument('source', metavar='MANUSCRIPT',
                        help='the .odt manuscript: a path, a file:// URL, or an smb:// URL '
                             'of a share mounted in Files')
    parser.add_argument('--volume', type=int, required=True, help='volume number, 1 or more')
    parser.add_argument('--first-release', required=True, metavar='YYYY-MM-DD',
                        help='release date of the first section')
    parser.add_argument('--together', type=int, default=1, metavar='N',
                        help='sections that release together with the first (default 1)')
    parser.add_argument('--time', default='09:00', metavar='HH:MM', help='release time (default 09:00)')
    parser.add_argument('--zone', default='America/Los_Angeles', help='IANA zone of the time')
    parser.add_argument('--dest', type=Path, metavar='DIR',
                        help='output directory (default src/prose/volume-N)')
    parser.add_argument('--heading-style', default='Heading_20_2',
                        help='style of a section heading (default Heading_20_2)')
    parser.add_argument('--back-matter-style', default='Heading_20_1',
                        help='style of the back-matter heading (default Heading_20_1)')
    parser.add_argument('--log-style', default='normal',
                        help='style of a log paragraph (default normal)')
    parser.add_argument('--force', action='store_true',
                        help='write into a destination that has entries: replace the files that '
                             'differ, keep the ones that match, leave the rest alone')
    parser.add_argument('--dry-run', action='store_true', help='check everything, write nothing')
    args = parser.parse_args()
    if args.volume < 1 or args.together < 1:
        die('--volume and --together must be 1 or more')
    try:
        args.first_release = date.fromisoformat(args.first_release)
        args.time = time.fromisoformat(args.time)
        args.zone = ZoneInfo(args.zone)
    except (ValueError, ZoneInfoNotFoundError) as error:
        die(f'invalid --first-release, --time or --zone: {error}')
    args.given = args.source
    args.source = resolve_source(args.source)
    args.dest = (args.dest.expanduser().resolve() if args.dest
                 else SITE / 'src' / 'prose' / f'volume-{args.volume}')
    return args


def build_sections(blocks, acts, defs, args):
    """Splits the blocks into sections and checks their order; returns a list of dicts."""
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
        kind, title, chapter, pov = parse_heading(plain(blocks[start]))
        if kind == 'chapter':
            if chapter != chapter_expected:
                die(f'chapter {chapter} found where {chapter_expected} was expected')
            chapter_expected += 1
        if kind == 'interlude':
            interludes += 1
        act = [n for p, n in acts if p <= start]
        sections.append({
            'order': number + 1, 'kind': kind, 'title': title, 'chapter': chapter, 'pov': pov,
            'act': act[-1] if act else None, 'body': blocks[start + 1:end],
            'name': file_name(kind, chapter, interludes)})
    return sections


def render_section(section, defs, args):
    """Returns (Markdown body, word count of the source) and checks every paragraph's words."""
    texts = [plain(b) for b in section['body']]
    words = sum(len(t.split()) for t in texts)
    is_log = section['kind'] in LOG_KINDS
    paragraphs, scene_breaks, misplaced = [], 0, []
    for block, text in zip(section['body'], texts):
        if not text.strip():
            continue
        logged = args.log_style in chain(defs, block.get(q('text', 'style-name'), ''))
        if logged != is_log:
            misplaced.append(f'{section["name"]}: {text.strip()[:50]!r}')
        if text.strip() == '***':
            paragraphs.append('***')
            scene_breaks += 1
            continue
        rendered = render(block, defs)
        if len(unmark(rendered).split()) != len(text.split()):
            die(f'{section["name"]}: a paragraph has {len(unmark(rendered).split())} words written, '
                f'{len(text.split())} in the source: {text.strip()[:80]!r}')
        paragraphs.append(rendered)
    written = sum(len(unmark(item).split()) for item in paragraphs if item != '***')
    if written != words - scene_breaks:
        die(f'{section["name"]}: {written} words written, {words - scene_breaks} in the source')
    if is_log:
        paragraphs = ['<div class="prose__log">'] + paragraphs + ['</div>']
    return '\n\n'.join(paragraphs) + '\n', words, misplaced


def front_matter(section, args):
    head = ['---', f'volume: {args.volume}', f'order: {section["order"]}', f'kind: {section["kind"]}']
    if section['act']:
        head.append(f'act: {section["act"]}')
    if section['chapter']:
        head.append(f'chapterNumber: {section["chapter"]}')
    if section['pov']:
        head.append(f'pov: {section["pov"]}')
    head += [f'title: {json.dumps(section["title"], ensure_ascii=False)}',
             f'publishDate: {release_stamp(section["order"], args)}', '---', '']
    return '\n'.join(head) + '\n'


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


def report_unmatched(existing, results):
    """Lists the entries of the destination that no section writes; they are never touched."""
    names = {section['name'] for section, _, _ in results}
    extra = [entry.name for entry in existing if entry.name not in names]
    if extra:
        print(f'left alone, no section in the manuscript: {", ".join(extra)}')


def main():
    if os.geteuid() == 0:
        die('run as a normal user, not root')
    args = parse_args()
    if not args.source.is_file():
        die(f'{args.given} is not a file (resolved to {args.source})')
    if args.source.suffix.lower() != '.odt':
        die(f'{args.given} is not an .odt file')
    config = SITE / 'src' / 'content.config.ts'
    if not config.is_file() or 'kind: z.enum' not in config.read_text(encoding='utf-8'):
        die(f'{config} does not define the kind field')
    existing = sorted(args.dest.glob('*')) if args.dest.exists() else []
    if existing and not args.dry_run and not args.force:
        die(f'{args.dest} already holds {len(existing)} entries; --force replaces the files that '
            'differ')
    content, defs = load(args.source)
    blocks, acts = split_document(content)
    sections = build_sections(blocks, acts, defs, args)
    results, misplaced = [], []
    for section in sections:
        body, words, wrong = render_section(section, defs, args)
        misplaced += wrong
        results.append((section, front_matter(section, args) + body, words))
    if misplaced:
        die('log-style paragraphs outside an interlude or the epilogue, or other styles inside one: '
            + '; '.join(misplaced[:5]))
    total = sum(words for _, _, words in results)
    span = f'{release_stamp(1, args)} to {release_stamp(len(results), args)}'
    if args.dry_run:
        same = 0
        for section, text, words in results:
            target = args.dest / section['name']
            state = ''
            if target.is_file():
                same += target.read_text(encoding='utf-8') == text
                state = ', same as the file there' if target.read_text(encoding='utf-8') == text \
                    else ', differs from the file there'
            print(f'[DRY RUN] {section["name"]}: {words} words, '
                  f'{release_stamp(section["order"], args)}{state}')
        print(f'[DRY RUN] {len(results)} files would be written to {args.dest} ({total} words); {span}')
        if existing:
            print(f'[DRY RUN] {same} of {len(results)} match the {len(existing)} entries already there')
            if not args.force:
                print('[DRY RUN] a real run needs --force while the destination holds entries')
        report_unmatched(existing, results)
        return 0
    for section, _, _ in results:
        target = args.dest / section['name']
        if target.is_symlink() or (target.exists() and not target.is_file()):
            die(f'{target} is not a regular file')
    args.dest.mkdir(parents=True, exist_ok=True)
    created, replaced, kept = [], {}, 0
    try:
        for section, text, _ in results:
            target = args.dest / section['name']
            if target.exists():
                old = target.read_text(encoding='utf-8')
                if old == text:
                    kept += 1
                    continue
                target.write_text(text, encoding='utf-8')
                replaced[target] = old
            else:
                with open(target, 'x', encoding='utf-8') as handle:
                    handle.write(text)
                created.append(target)
    except OSError as error:
        stuck = restore(created, replaced)
        note = f'; could not restore {", ".join(stuck)}' if stuck else ''
        die(f'write failed, new files removed and replaced files restored: {error}{note}')
    print(f'{len(created)} files written, {len(replaced)} replaced, {kept} unchanged in {args.dest} '
          f'({total} words); {span}')
    report_unmatched(existing, results)
    return 0


if __name__ == '__main__':
    sys.exit(main())
