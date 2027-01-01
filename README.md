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
│   │   ├── Subscribe.astro
│   │   ├── TabGroup.astro
│   │   ├── ThemeToggle.astro
│   │   └── Writing.astro
│   ├── config/                  # page data: about, games, writing, nonprofit, contact, subscribe, platforms
│   ├── content.config.ts        # schema for the prose collection
│   ├── prose/
│   │   └── volume-1/
│   ├── lib/
│   │   ├── features.js          # feature flags
│   │   ├── prose.js             # shared sort/filter/reading-stat helpers
│   │   └── volumes.js           # distinct volume numbers in a chapter list
│   ├── layouts/
│   │   └── Layout.astro
│   ├── pages/
│   │   ├── 404.astro
│   │   ├── [section].astro  # /games, and /writing once a volume has a chapter
│   │   ├── index.astro
│   │   ├── rss.xml.js
│   │   ├── subscribe.astro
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
│       ├── subscribe.js         # newsletter sign-up submission
│       ├── tabs.js              # tab group wiring
│       └── theme.js             # stored theme choice
├── docs/
│   ├── prose.md                     # writing, converting and releasing sections
│   └── style_profile_base_site.md   # style profile read by the checker
├── .github/
│   └── workflows/
│       ├── deploy.yml
│       └── keepalive.yml
├── scripts/
│   ├── check_styles.py              # style checker; docs/style_profile_base_site.md
│   ├── convert_prose.sh             # volume number to manuscript, then the converter
│   ├── convert_prose_from_odt.py    # manuscript .odt to prose Markdown files
│   ├── export_prose.py              # volume to Royal Road, Patreon and Ream pages and schedules
│   ├── export_prose.sh              # export_prose.py by volume number; -n for a dry run
│   ├── list_platform_icons.py       # saved platform icon files to src/config/platform_icons.ts
│   ├── list_platform_icons.sh       # list_platform_icons.py; -n for a dry run
│   ├── set_release_dates.py         # volume to the publishDate of every section
│   ├── set_release_dates.sh         # set_release_dates.py by volume number; -n for a dry run
│   └── prose.env.example            # template of the ignored scripts/prose.env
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

## Scripts

The scripts in `scripts/` are Python except `convert_prose.sh`, `export_prose.sh`, `list_platform_icons.sh` and `set_release_dates.sh`, which are Bash.
The commands below run from the project root.

| Script | Action |
| :--- | :--- |
| `scripts/check_styles.py` | Checks the SCSS in `src/styles` and the markup that uses it against `docs/style_profile_base_site.md`. It prints one line per rule with the items checked and the violations, then each error and warning, and exits 1 on an error. It does not compile Sass. |
| `scripts/convert_prose.sh` | Finds the manuscript of a volume from `scripts/prose.env`, which git ignores, and runs `convert_prose_from_odt.py` on it as a dry run. `-w` writes the files and `-l` prints the manuscript location. `scripts/prose.env.example` shows the layout. See [docs/prose.md](docs/prose.md#finding-a-manuscript-by-volume). |
| `scripts/convert_prose_from_odt.py` | Converts a manuscript `.odt` into one dated Markdown file per section under `src/prose/volume-N/`. See [docs/prose.md](docs/prose.md). |
| `scripts/export_prose.py` | Writes one paste-ready HTML page per section of a volume and a schedule table for Royal Road (`schedule.md`), Patreon (`schedule_patreon.md`) and Ream (`schedule_ream.md`) to `exports/volume-N/`, which git ignores. It reads `src/prose/volume-N/` and changes nothing there. The `publishDate` of a section is its public release, which the website and Royal Road share; the Patreon and Ream tables show the paid release of each section: all of act 1 at the first release time, then one section a week; the Patreon table also shows whether each post is public or paid and its act. |
| `scripts/export_prose.sh` | Runs `export_prose.py` for a volume and overwrites the files already there; `-n` runs it as a dry run. `-p` picks the platform, `-z` the time zone and `-d` the destination; options after `VOLUME` go to the exporter. |
| `scripts/list_platform_icons.py` | Lists the icon files saved by hand under `public/app/img` as `platform-<key>.<extension>`, and as `platform-<key>-white.<extension>` for a white version, in `src/config/platform_icons.ts`. Nothing is downloaded. `-n` reports the files found and writes nothing. |
| `scripts/list_platform_icons.sh` | Runs `list_platform_icons.py`; `-n` runs it as a dry run. |
| `scripts/set_release_dates.py` | Sets the `publishDate` of every section of a volume to the public release schedule and changes no other line: two sections a day until the volume reaches 10,000 words, one every two days until 20,000, one every three days until day 42, then one a week. `-v N` is the volume, `-r DATE` the first release date, `-T TIME` the time (default 09:00), `-z ZONE` the time zone and `-n` a dry run. |
| `scripts/set_release_dates.sh` | Runs `set_release_dates.py` for a volume; `-n` runs it as a dry run. `-r` gives the first release date, which otherwise comes from `RELEASE_<VOLUME>` in `scripts/prose.env`; `-T` and `-z` set the time and the time zone. |

```bash
python3 scripts/check_styles.py --profile docs/style_profile_base_site.md
python3 scripts/check_styles.py --self-test
scripts/convert_prose.sh -l 2
scripts/export_prose.py -v 1 -n
scripts/export_prose.sh 1
scripts/export_prose.sh -n 1
scripts/set_release_dates.sh -n -r 2027-01-01 1
scripts/list_platform_icons.sh -n
```

`export_prose.py` takes `-v N` (`--volume`, required), `-z ZONE` (`--zone`, default
`America/Los_Angeles`), `-p NAME` (`--platform`: `royalroad`, `patreon`, `ream` or `all`, the
default), `-d DIR` (`--dest`), `-f` (`--force`) to overwrite files already there and `-n`
(`--dry-run`) to write nothing. It
stops without writing when a section's front matter or Markdown does not parse or a paragraph's
words change in conversion.

## Deployment

Pushing to `main` triggers `.github/workflows/deploy.yml`, which builds
the site (`withastro/action`) and deploys it (`actions/deploy-pages`).
There is no manual deploy step and no `gh-pages` package.

The deploy workflow's `schedule:` trigger rebuilds the site at 9:03 am
Pacific on each day a section releases - see [docs/prose.md](docs/prose.md).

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

## Newsletter sign-up

The `/subscribe` page, linked from the footer, posts to the `/subscribe` route of the Worker that
receives the Contact form, with the same `PUBLIC_CONTACT_FORM_TOKEN`. The choices (weekly or
monthly, writing and games, updates and releases) and the messages are in
`src/config/subscribe.ts`, and `src/utils/subscribe.js` submits the form. The Worker mails a
confirmation link and adds the address to Resend only after the link is opened; the link returns
to `/subscribe?status=confirmed`, `invalid` or `error`, and the page shows that outcome centered in the window. A choice
added to the config needs the Worker and the Resend topics changed; the Worker's setup is in its
README.

## Analytics

The build adds the Cloudflare Web Analytics beacon to every page when `PUBLIC_CF_ANALYTICS_TOKEN`
is set: the repository's Actions secret in CI, `.env` locally. Without it no beacon is added.
Counts by path are in the Cloudflare dashboard under Web Analytics.

## Content

### Home page sections

The home page's data lives in TypeScript files in `src/config/`: `about.ts`
(portrait and paragraphs), `games.ts` (one entry per game, in the Games and Indie lists), `writing.ts` (one
entry per volume), `nonprofit.ts` (logo, text and links) and `contact.ts` (the
form). The types are in `src/config/types.ts`. Adding, removing, or reordering a
game or a volume means editing its array; the array order is the tab order. An
entry's `image` is a path under `public/`, and `details` is an HTML fragment.
No `.astro` file holds this data. A new volume needs an entry with
`volume: N` in `writing.ts` and a cover at the entry's `image` path
(`public/app/img/project-volume-N.webp`); its tab appears once the volume
has a published chapter.

The Games and Writing sections also have pages of their own, `/games` and
`/writing`, which the header menu links to; `/writing` exists once a volume has a
published chapter. The Indie list of `games.ts` shows on `/games` only.

A volume's optional `front` field holds the advance-review notice, the title
page lines and the copyright page. The volume's table of contents page
(`/volumes/N/`) shows them above the chapter list; a volume without `front`
shows none, so removing the field removes all three. The unreleased sections of the volume follow
the chapter list as disabled buttons with their release date and time.

### Chapters

Writing a section, converting a manuscript and the release schedule are in
[docs/prose.md](docs/prose.md).

## Resources

[Astro documentation](https://docs.astro.build)
