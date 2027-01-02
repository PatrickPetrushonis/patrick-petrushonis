# Prose

Writing, converting and releasing the sections of a volume.

## Chapters

A new section is a new Markdown file at
`src/prose/volume-N/` (the collection itself is named `prose` in
`content.config.ts`): `prologue.md`, `chapter-NN.md`, `interlude-NN.md` or
`epilogue.md`, with this frontmatter:

```yaml
---
volume: 1
order: 3
kind: chapter
act: 1
chapterNumber: 2
pov: NAME
title: "Chapter Title"
publishDate: 2027-01-01T09:00:00-08:00
description: "One or two sentences - used as both the page's meta description and the RSS item description."
---
```

`kind` is `prologue`, `chapter`, `interlude` or `epilogue`. `act` (1 to 3) is
left out before the first act. `chapterNumber` and `pov` belong to chapters
only. `description` is optional.

- `publishDate` is an unquoted timestamp with an offset
  (`2027-01-01T09:00:00-08:00`), not a quoted string - the schema expects a real date
  value, not text. A release at 9:00 am Pacific is `-08:00` from early November to mid-March
  and `-07:00` otherwise.
- **Sort order comes entirely from `order` in the frontmatter, not the
  filename.** Renaming `chapter-03.md` to something else changes
  nothing about where it appears; only `order` does.
- Word count and reading time are computed from the chapter text in
  `src/lib/prose.js`, never authored. Reading time is the word count
  divided by 200, rounded, with a minimum of 1 minute.
- Nothing checks for a duplicate or skipped `order` or `chapterNumber`
  within a volume.

## Converting a manuscript

`scripts/convert_prose_from_odt.py` converts a manuscript `.odt` into one Markdown
file per section under `src/prose/volume-N/`, with the frontmatter above
and a `publishDate` for each. It needs Python 3.9 or later and runs from the
project root. Check the manuscript first with `--dry-run`, which writes nothing:

```bash
scripts/convert_prose_from_odt.py MANUSCRIPT.odt --volume 2 --first-release 2027-09-17 --dry-run
```

Run the same command without `--dry-run` to write the files.

| Argument | Meaning |
| :--- | :--- |
| `MANUSCRIPT.odt` | The manuscript. A relative path or an absolute path. |
| `--volume N` | The volume number. It sets `volume` in the frontmatter and the output directory `src/prose/volume-N/`. |
| `--first-release YYYY-MM-DD` | The release date of the first section. |
| `--together N` | How many sections, from the first, release together on that date (default 1). Each later section releases a week after the one before it. |
| `--time HH:MM` and `--zone ZONE` | The release time and its IANA zone (default `09:00` and `America/Los_Angeles`). The offset in each `publishDate` follows daylight saving time. |
| `--dest DIR` | An output directory in place of `src/prose/volume-N/`. |
| `--heading-style`, `--back-matter-style`, `--log-style` | The manuscript's paragraph style names (defaults `Heading_20_2`, `Heading_20_1` and `normal`). |
| `--dry-run` | Checks the manuscript and lists each file with its word count and release time. Where files already exist it reports whether each one matches. |

- The manuscript's headings are `Prologue`, `Chapter N - Title (POV)` with an
  upper-case point of view, `Interlude - Title` and `Epilogue - Title`.
  Chapters count up from 1. A table whose text is `Act I`, `Act II` or `Act III`
  starts an act. Interlude and epilogue text in the log style is wrapped in
  `<div class="prose__log">`.
- The script refuses a destination that already holds files and stops without
  writing when a heading does not parse or a paragraph's words change in
  conversion.
- After a run, check the files with `npm run build`; a section dated in the
  future appears only after its release date.

### Finding a manuscript by volume

`scripts/convert_prose.sh VOLUME` finds the manuscript of a volume and runs the converter on it as
a dry run. `-w` writes the files, `-l` prints the manuscript location and runs nothing, and every
option after `VOLUME` goes to the converter. It reads `scripts/prose.env`, which is gitignored;
`scripts/prose.env.example` shows the layout. An `smb://` manuscript needs its share mounted in
Files.

| Setting | Meaning |
| :--- | :--- |
| `MANUSCRIPT_TEMPLATE` | The manuscript's path, `file://` URL or `smb://` URL, with `{N}` in place of the volume number. |
| `RELEASE_N` | The first release date of volume N, passed as `-r`. |
| `TOGETHER_N` | The sections of volume N that release together, passed as `-t`. |

```bash
scripts/convert_prose.sh -l 2
scripts/convert_prose.sh 2 -r 2027-09-17
scripts/convert_prose.sh -w 2 -r 2027-09-17
```

## Setting the release dates

`scripts/set_release_dates.sh VOLUME` rewrites the `publishDate` line of every section of a volume
to the public release schedule, which the website and Royal Road share, and changes nothing else.
`-r DATE` is the first release date (otherwise `RELEASE_N` from `scripts/prose.env`), `-T` the time,
`-z` the time zone and `-n` a dry run. The converter writes its own dates, so run this script after
every conversion.

| Phase | Releases |
| :--- | :--- |
| Batch | Two sections a day, until the volume reaches 10,000 words |
| Ramp | One section every 2 days, until 20,000 words |
| Middle | One section every 3 days, while the day is before day 42 |
| Weekly | One section a week from day 42 |

The thresholds come from one author's 2023 account of Royal Road's Rising Stars list, which Royal
Road has not confirmed. Patreon and Ream release the paid track: all of act 1 at the first release
time, then one section a week, so each later section is paid before it is public.
`scripts/export_prose.sh VOLUME` derives those dates from `publishDate` and writes the schedule
tables of the three platforms.

```bash
scripts/set_release_dates.sh -n -r 2027-01-01 1
scripts/set_release_dates.sh -r 2027-01-01 1
scripts/export_prose.sh 1
```

## Platform links

`src/config/platforms.ts` holds the Royal Road, Patreon and Ream addresses, each the address of the series
or of the author's page on the platform, and the platform's icon file under `public/app/img/`; without
one the icon is a generic outline. The icon files come from each platform's brand kit and are saved by
hand as `public/app/img/platform-<key>.<extension>` (`royalroad`, `patreon`, `ream`, `goodreads`,
`github`, `instagram` or `linkedin`), with a white version as `platform-<key>-white.<extension>` for a
dark background. The footer bar is dark in both themes, so it draws the white file when there is one;
the Writing panel shows the white file in the dark theme. `scripts/list_platform_icons.sh` lists the
files present in `src/config/platform_icons.ts`, which `platforms.ts` and the footer read; `-n`
reports without writing, and nothing is downloaded. The Writing panel of volume 1 shows a row
under the start link: an icon for each platform, then the feed icon, and below the row a line links to eidetus.com. A platform icon is a link
when its `href` is set and a plain icon when it is empty. The latest released chapter shows "Read ahead on Patreon / Ream" where
the next-chapter link would be, with a link on each platform name whose `href` is set.

## How chapter releases work

Read this before writing a chapter ahead of its release date.

This is a static site with no server checking the date on each request.
A chapter's `publishDate` is evaluated at build time, when `npm run build`
runs or the deploy workflow rebuilds the site. A chapter dated
tomorrow appears on the first rebuild after that time has passed.

The volume page (`/volumes/N/`) lists each unreleased section of the volume below the chapter list, as a disabled button with the section's heading and its release date and time in Pacific time (`America/Los_Angeles`). Only the heading and the date are built; the text of a section is built once it is released. The dev server lists every section as released, so these buttons appear only in the output of `npm run build`, which `npm run preview` serves.

The deploy workflow rebuilds the site on every push to `main`, on a
manual `workflow_dispatch` run, and on a `schedule:` trigger that runs at 16:03 and 17:03
UTC every day from 2027-01-01 to 2027-02-11 and every Friday. A chapter written and committed in
advance goes live on the first run after its `publishDate`. Cron runs
in UTC: the 16:03 run is 9:03 am Pacific in daylight time and the 17:03
run is 9:03 am Pacific in standard time, so the other run of each
season is a spare rebuild. GitHub can start a scheduled run late under
load, so a chapter can appear several minutes after its time.

`SHOW_PROSE` in `src/lib/features.js` controls the Writing section and its
header link. Both render only when it is true and a volume has a published
chapter.

GitHub disables scheduled workflows in a public repository after 60
days without repository activity. `.github/workflows/keepalive.yml`
makes an empty commit when the last commit is 45 days old; whether a
bot commit counts as activity is unconfirmed.
