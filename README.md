# patrickpetrushonis.github.io

Personal portfolio and serial fiction site, built with Astro 7
(`^7.3.5`). Originally a Vite + React project; converted to Astro's
`astro-static` profile with the same portfolio content, SCSS, and
visual design, served via a custom domain over GitHub Pages.

## How weekly chapter releases actually work

Read this before writing a chapter ahead of its release date.

This is a static site: there is no server checking the current date on
each visitor's request. A chapter's `publishDate` is only evaluated
**at build time** - when `npm run build` runs, or when the deploy
workflow rebuilds the site on a push. A chapter dated for next Monday
does not appear on Monday on its own. It appears the next time the
site is actually rebuilt *after* that date has passed.

The deploy workflow rebuilds the site on every push to `main`, on a
manual `workflow_dispatch` run, and on a `schedule:` trigger that runs
every Friday at 16:03 and 17:03 UTC. A chapter written and committed in
advance goes live on the first run after its `publishDate`. Cron runs
in UTC: the 16:03 run is 9:03 am Pacific in daylight time and the 17:03
run is 9:03 am Pacific in standard time, so the other run of each
season is a spare rebuild. GitHub can start a scheduled run late under
load, so a chapter can appear several minutes after its time.

GitHub disables scheduled workflows in a public repository after 60
days without repository activity. `.github/workflows/keepalive.yml`
makes an empty commit when the last commit is 45 days old; whether a
bot commit counts as activity is unconfirmed.

## Before this works

- `npm install @astrojs/rss` - not currently a dependency;
  `src/pages/rss.xml.js` imports it and the build will fail without
  it.
- Confirm `site` is set in `astro.config.mjs`. RSS feed item links are
  generated from it; without it, feed links won't resolve to full
  URLs.
- `rss.xml.js` currently has placeholder feed title/description text
  (`'Series title goes here'` / `'Series description goes here.'`) -
  replace both before this goes live. Unlike the chapter `.md`
  placeholders, these don't visually stand out as fake.

## Project Structure

```text
/
├── public/
│   └── app/img/                 # referenced from source as /app/img/... - never
│                                 # via a relative path into public/, since Vite
│                                 # doesn't resolve public/ assets that way
├── src/
│   ├── components/
│   │   ├── Footer.astro
│   │   ├── Header.astro
│   │   ├── Home.astro
│   │   └── ScrollToTop.astro
│   ├── content/
│   │   ├── projects/
│   │   │   └── projects.json    # the Game Development and Prose Writing cards
│   │   └── prose/
│   │       └── volume-1/            # prologue.md, chapter-01.md to chapter-50.md,
│   │                                 # interlude-01.md, interlude-02.md, epilogue.md
│   ├── content.config.ts        # schema for both collections above
│   ├── lib/
│   │   └── prose.js             # shared sort/filter/reading-stat helpers
│   ├── layouts/
│   │   └── Layout.astro
│   ├── pages/
│   │   ├── 404.astro
│   │   ├── index.astro
│   │   ├── rss.xml.js
│   │   └── volumes/
│   │       └── [volume]/
│   │           ├── index.astro  # one route, every volume's table of contents
│   │           └── [slug].astro # one route, every section of the volume
│   ├── styles/
│   │   ├── components/           # Header, Footer, Layout, Main partials
│   │   ├── pages/                 # About, Banner, Buttons, Projects, Sections
│   │   ├── utilities/             # variables, functions, mixins, helpers
│   │   └── main.scss              # entry point; @use's the above
│   └── utils/
│       ├── layout.js
│       ├── pre.js
│       └── scroll.js
├── .github/
│   └── workflows/
│       ├── deploy.yml
│       └── keepalive.yml
├── scripts/
│   ├── check_styles.py              # style checker; docs/style_profile_base_site.md
│   └── convert_odt_to_prose.py      # manuscript .odt to prose Markdown files
└── package.json
```

No frontend framework is installed; every component is a plain
`.astro` file. Client-side interactivity (scroll-triggered classes,
smooth-scroll offsets, hash navigation, header and footer padding) lives in
`src/utils/*.js`, imported directly into each component's own
`<script>` tag rather than through a framework integration.

## Content

### Projects

The Game Development and Prose Writing sections' data lives in
`src/content/projects/projects.json`,
typed by the schema in `src/content.config.ts`. Adding, removing, or
reordering a project means editing that JSON file. `order` is a plain
number, not a string, so no parsing is needed to sort by it. Nothing
in any `.astro` file hardcodes project data directly.

### Chapters

A new section is a new Markdown file at
`src/content/prose/volume-N/` (the collection itself is named `prose` in
`content.config.ts`): `prologue.md`, `chapter-NN.md`, `interlude-NN.md` or
`epilogue.md`, with this frontmatter:

```yaml
---
volume: 1
order: 3
kind: chapter
act: 1
chapterNumber: 2
pov: LILY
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
- Word count and estimated reading time are never authored by hand -
  both are computed from the actual chapter text in
  `src/lib/prose.js`, so they can't drift from the real content as
  a chapter is edited. The reading-time estimate uses a fixed 200
  words/minute constant, defined in that same file, with no particular
  citation behind it - a rough approximation, not a measured figure.
- Nothing currently checks for a duplicate or skipped `order` or
  `chapterNumber` within a volume. Getting this right is a manual
  responsibility for now.

### Converting a manuscript

`scripts/convert_odt_to_prose.py` converts a manuscript `.odt` into one Markdown
file per section under `src/content/prose/volume-N/`, with the frontmatter above
and a `publishDate` for each. It needs Python 3.9 or later and runs from the
project root. Check the manuscript first with `--dry-run`, which writes nothing:

```bash
scripts/convert_odt_to_prose.py MANUSCRIPT.odt --volume 2 --first-release 2027-09-17 --dry-run
```

Run the same command without `--dry-run` to write the files.

| Argument | Meaning |
| :--- | :--- |
| `MANUSCRIPT.odt` | The manuscript. A relative path or an absolute path. |
| `--volume N` | The volume number. It sets `volume` in the frontmatter and the output directory `src/content/prose/volume-N/`. |
| `--first-release YYYY-MM-DD` | The release date of the first section. |
| `--together N` | How many sections, from the first, release together on that date (default 1). Each later section releases on the next Friday. |
| `--time HH:MM` and `--zone ZONE` | The release time and its IANA zone (default `09:00` and `America/Los_Angeles`). The offset in each `publishDate` follows daylight saving time. |
| `--dest DIR` | An output directory in place of `src/content/prose/volume-N/`. |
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

## Commands

All commands run from the project root:

| Command | Action |
| :--- | :--- |
| `npm install` | Installs dependencies |
| `npm run dev` | Starts the local dev server at `localhost:4321` |
| `npm run type-check` | Runs `astro check` on its own |
| `npm run build` | Runs `type-check`, then builds to `./dist/`; a type error fails the build, not just the check |
| `npm run preview` | Previews the production build locally |
| `npm run lint` | Runs ESLint over the project |

## Deployment

Pushing to `main` triggers `.github/workflows/deploy.yml`, which
builds the site (`withastro/action`) and deploys it
(`actions/deploy-pages`) automatically. There is no manual deploy
step and no `gh-pages` package. The original Vite + React version of
this repo used `npm run deploy` (the `gh-pages` CLI, pushing to a
`gh-pages` branch); that workflow is fully retired.

The deploy workflow's `schedule:` trigger rebuilds the site every
Friday - see "How weekly chapter releases actually work" above.

The site is served through a custom domain (CNAME), configured in this
repo's GitHub Pages settings; the domain, not the raw
`*.github.io` URL, is what visitors and any existing links should
resolve to.

## Contact form

The Contact section posts to a Cloudflare Worker that mails the message through Resend. The form's
endpoint, fields and messages are in `src/utils/contact.config.ts`; `src/utils/contact.js` submits it.

The Worker checks a shared token that the build bakes into the bundle. Set the repository's Actions
secret `PUBLIC_CONTACT_FORM_TOKEN` to the Worker's `CONTACT_FORM_TOKEN` value; a build without it sends
an empty header and the Worker answers `403`. To submit the form from `npm run dev`, copy `.env.example`
to `.env` and fill it.

## Known gaps

- **A volume's card in the Prose Writing section is added by hand.** A new
  volume needs an entry with `id` `volume-N` and `category`
  `prose-writing` in `src/content/projects/projects.json`, and a cover
  image at `public/app/img/project-volume-N.webp`. The card and the
  header's volume link appear once the volume has a published chapter;
  both come from the collection, so neither needs a template edit.
- **No series landing page exists** connecting the volumes to each
  other - currently `/volumes/1/`, `/volumes/2/`, etc. are only
  reachable directly or from each other's chapter pages, not from one
  shared entry point.
- **`package.json`'s `"name"` field is still `"master-config-template"`**
  - the generic scaffold's default, never renamed to reflect this
  project.

## Learn more

[Astro documentation](https://docs.astro.build)