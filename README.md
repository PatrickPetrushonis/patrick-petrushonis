# patrickpetrushonis.github.io

Personal portfolio and serial fiction site, built with Astro 7
(`^7.4.13`) and served from GitHub Pages on a custom domain.

## Project Structure

```text
/
├── public/
│   └── app/img/                 # referenced from source as /app/img/... - never
│                                 # via a relative path into public/, since Vite
│                                 # doesn't resolve public/ assets that way
├── src/
│   ├── components/
│   │   ├── Contact.astro
│   │   ├── Footer.astro
│   │   ├── Games.astro
│   │   ├── Header.astro
│   │   ├── Home.astro
│   │   ├── Nonprofit.astro
│   │   ├── PageSection.astro
│   │   ├── ScrollToTop.astro
│   │   ├── TabGroup.astro
│   │   ├── ThemeToggle.astro
│   │   └── Writing.astro
│   ├── config/                  # home page data: about, games, writing, nonprofit, contact
│   ├── content.config.ts        # schema for the prose collection
│   ├── prose/
│   │   └── volume-1/            # prologue.md, chapter-01.md to chapter-50.md,
│   │                             # interlude-01.md, interlude-02.md, epilogue.md
│   ├── lib/
│   │   ├── features.js          # feature flags
│   │   ├── prose.js             # shared sort/filter/reading-stat helpers
│   │   └── volumes.js           # distinct volume numbers in a chapter list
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
│   │   ├── base/                  # element rules, grid
│   │   ├── components/            # one partial per component, with its tokens
│   │   ├── utilities/             # variables, functions, mixins, helpers
│   │   └── main.scss              # entry point; @use's the above
│   └── utils/
│       ├── contact.js           # contact form submission
│       ├── footer.config.ts     # footer text and social links
│       ├── header.js            # header slim state and menu toggle
│       ├── layout.js            # header and footer padding
│       ├── pre.js               # dedents <pre> blocks
│       ├── scroll.js            # scroll helpers
│       ├── share.js             # chapter share button
│       ├── tabs.js              # tab group wiring
│       └── theme.js             # stored theme choice
├── docs/
│   └── style_profile_base_site.md   # style profile read by the checker
├── .github/
│   └── workflows/
│       ├── deploy.yml
│       └── keepalive.yml
├── scripts/
│   ├── check_styles.py              # style checker; docs/style_profile_base_site.md
│   └── convert_odt_to_prose.py      # manuscript .odt to prose Markdown files
└── package.json
```

No frontend framework is installed; every component is a plain `.astro`
file. Client-side behavior lives in `src/utils/*.js`, imported by the
`<script>` tag of the component or page that uses it.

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

Style check: `python3 scripts/check_styles.py --profile docs/style_profile_base_site.md`

## Deployment

Pushing to `main` triggers `.github/workflows/deploy.yml`, which builds
the site (`withastro/action`) and deploys it (`actions/deploy-pages`).
There is no manual deploy step and no `gh-pages` package.

The deploy workflow's `schedule:` trigger rebuilds the site every
Friday - see "How chapter releases work" below.

The site is served through a custom domain (CNAME), configured in this
repo's GitHub Pages settings; the domain, not the raw
`*.github.io` URL, is what visitors and any existing links should
resolve to.

## Contact form

The Contact section posts to a Cloudflare Worker that mails the message through Resend. The form's
endpoint, fields and messages are in `src/config/contact.ts`; `src/utils/contact.js` submits it.

The Worker checks a shared token that the build bakes into the bundle. Set the repository's Actions
secret `PUBLIC_CONTACT_FORM_TOKEN` to the Worker's `CONTACT_FORM_TOKEN` value; a build without it sends
an empty header and the Worker answers `403`. To submit the form from `npm run dev`, copy `.env.example`
to `.env` and fill it.

## Analytics

The build adds the Cloudflare Web Analytics beacon to every page when `PUBLIC_CF_ANALYTICS_TOKEN`
is set: the repository's Actions secret in CI, `.env` locally. Without it no beacon is added.
Counts by path are in the Cloudflare dashboard under Web Analytics.

## Content

### Home page sections

The home page's data lives in TypeScript files in `src/config/`: `about.ts`
(portrait and paragraphs), `games.ts` (one entry per game), `writing.ts` (one
entry per volume), `nonprofit.ts` (logo, text and links) and `contact.ts` (the
form). The types are in `src/config/types.ts`. Adding, removing, or reordering a
game or a volume means editing its array; the array order is the tab order. An
entry's `image` is a path under `public/`, and `details` is an HTML fragment.
No `.astro` file holds this data. A new volume needs an entry with
`volume: N` in `writing.ts` and a cover at the entry's `image` path
(`public/app/img/project-volume-N.webp`); its tab appears once the volume
has a published chapter.

A volume's optional `front` field holds the advance-review notice, the title
page lines and the copyright page. The volume's table of contents page
(`/volumes/N/`) shows them above the chapter list; a volume without `front`
shows none, so removing the field removes all three.

### Chapters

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

### Converting a manuscript

`scripts/convert_odt_to_prose.py` converts a manuscript `.odt` into one Markdown
file per section under `src/prose/volume-N/`, with the frontmatter above
and a `publishDate` for each. It needs Python 3.9 or later and runs from the
project root. Check the manuscript first with `--dry-run`, which writes nothing:

```bash
scripts/convert_odt_to_prose.py MANUSCRIPT.odt --volume 2 --first-release 2027-09-17 --dry-run
```

Run the same command without `--dry-run` to write the files.

| Argument | Meaning |
| :--- | :--- |
| `MANUSCRIPT.odt` | The manuscript. A relative path or an absolute path. |
| `--volume N` | The volume number. It sets `volume` in the frontmatter and the output directory `src/prose/volume-N/`. |
| `--first-release YYYY-MM-DD` | The release date of the first section. |
| `--together N` | How many sections, from the first, release together on that date (default 1). Each later section releases on the next Friday. |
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

## How chapter releases work

Read this before writing a chapter ahead of its release date.

This is a static site with no server checking the date on each request.
A chapter's `publishDate` is evaluated at build time, when `npm run build`
runs or the deploy workflow rebuilds the site. A chapter dated next
Friday appears on the first rebuild after that time has passed.

The deploy workflow rebuilds the site on every push to `main`, on a
manual `workflow_dispatch` run, and on a `schedule:` trigger that runs
every Friday at 16:03 and 17:03 UTC. A chapter written and committed in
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

## Resources

[Astro documentation](https://docs.astro.build)