<p align="center"><a href="https://ry-ops.github.io/DriveIQ/"><img src="docs/hero.svg" alt="DriveIQ: your vehicle's service history, reminders and manuals, with an assistant that answers from your own documents" width="100%"></a></p>

<p align="center">
<a href="https://github.com/ry-ops/DriveIQ/actions/workflows/ci.yml"><img src="https://github.com/ry-ops/DriveIQ/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
<a href="https://github.com/ry-ops/DriveIQ/actions/workflows/pages.yml"><img src="https://github.com/ry-ops/DriveIQ/actions/workflows/pages.yml/badge.svg?branch=main" alt="Website build status"></a>
</p>

# DriveIQ

Your vehicle's service history, reminders and manuals in one place, with **Aiana**, an assistant that answers from your own documents and cites the page. DriveIQ runs on your own Cloudflare account, behind a login only you can pass.

**[Drive the demo](https://ry-ops.github.io/DriveIQ/#dash)** · **[Try it on your own car](https://ry-ops.github.io/DriveIQ/planner/)** · **[Set it up](https://ry-ops.github.io/DriveIQ/setup/)** · **[Questions and answers](https://ry-ops.github.io/DriveIQ/#faq)**

<p align="center"><a href="https://ry-ops.github.io/DriveIQ/#dash"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/demo-dark.png"><img src="docs/screenshots/demo-light.png" alt="The website's demo dashboard: a road ahead with signs for the next services due, an odometer at 38,450 miles, a gauge reading 250 miles to the next service, and a warning lamp for each service" width="100%"></picture></a></p>

Hold the button on [the website](https://ry-ops.github.io/DriveIQ/) to drive a made-up car, and watch its services come due. The forecast there is the app's own code, so what you see is what DriveIQ does. The [service planner](https://ry-ops.github.io/DriveIQ/planner/) does the same sum for your car, with nothing to install and nothing saved.

## What it does

- **What's Next**: reminders and booked appointments, plus a forecast of each service on your maintenance schedule, by mileage and date.
- **Service history**: log what was done, when, at what mileage, and by whom.
- **Aiana**: ask about your vehicle in plain language. It searches your owner's manual and other documents, uses your service history and schedule, and shows the pages it answered from. It can also add or change reminders when you ask.
- **Your schedule, your specs**: the maintenance schedule starts with general intervals that you match to your owner's manual, and exact specs you confirm (oil capacity, part numbers) win over anything else.
- **Recalls**: one tap checks NHTSA for recalls on your make, model and year.

It has four screens: Home, Maintenance, Aiana and Settings. Select one to see it full size. The car in all of them is made up.

<p align="center">
<a href="docs/screenshots/home.png"><img src="docs/screenshots/home.png" alt="Home: a demo vehicle with its odometer, service history count and recalls, and a What's Next list of reminders and forecast services" width="49%" align="top"></a>
<a href="docs/screenshots/aiana.png"><img src="docs/screenshots/aiana.png" alt="Aiana: an answer about engine oil from a demo owner's manual, with thumbnails of the pages it used" width="49%" align="top"></a>
<a href="docs/screenshots/maintenance.png"><img src="docs/screenshots/maintenance.png" alt="Maintenance: upcoming services marked Overdue, Due soon or with the miles left, the service history below them, and a calendar" width="49%" align="top"></a>
<a href="docs/screenshots/settings.png"><img src="docs/screenshots/settings.png" alt="Settings: the maintenance schedule with miles and months for each service, the documents Aiana can search, and the specs you've confirmed" width="49%" align="top"></a>
</p>

## Set it up

[![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/ry-ops/DriveIQ)

**Before you click:** read [docs/SETUP.md](docs/SETUP.md), or follow the same guide as [a checklist that keeps your ticks](https://ry-ops.github.io/DriveIQ/setup/). Plan on about 20 minutes, most of it waiting.

1. [Get an Anthropic API key](https://ry-ops.github.io/DriveIQ/setup/#key), for Aiana's answers.
2. [Deploy to Cloudflare](https://ry-ops.github.io/DriveIQ/setup/#deploy) with the button above. It copies DriveIQ into a repository of your own and creates the database, storage and search index.
3. [Turn on the login](https://ry-ops.github.io/DriveIQ/setup/#login). DriveIQ stays locked until Cloudflare Access is in front of it.
4. [Add your vehicle and your owner's manual](https://ry-ops.github.io/DriveIQ/setup/#first-use), and ask Aiana a question.

DriveIQ is free. Cloudflare and Anthropic bill by usage beyond what their plans include. Each copy holds one vehicle and has one login, by design.

## How it's built

One Cloudflare Worker serves the app and its API:

| Piece | Cloudflare product |
|---|---|
| App (React) and API (Hono) | Workers, with static assets |
| Vehicle, service history, reminders, schedule | D1 |
| Page images of your documents | R2 |
| Document search | Vectorize, with Workers AI embeddings (`bge-base-en-v1.5`) |
| Aiana's answers | Claude (Haiku 5.5 by default) through AI Gateway |
| Login | Cloudflare Access, verified by the Worker on every API request |

Your documents are read in your browser and never leave your Cloudflare account, except for the excerpts sent to Claude with each question.

## Under the hood

Every request passes Cloudflare Access first, and the Worker checks the sign-in again itself before it touches your data:

<p align="center"><img src="docs/animations/how-it-works.svg" alt="Animated diagram: a request goes from the browser through Cloudflare Access to the DriveIQ Worker, which checks the Access token, then uses Workers AI, Vectorize, D1, AI Gateway with Claude, and R2" width="100%"></p>

Uploading a manual: the PDF is read in your browser, and only its text and page images are sent on. Use a PDF with real text in it, because a scan has no words for Aiana to find:

<p align="center"><img src="docs/animations/upload-pipeline.svg" alt="Animated diagram: the browser splits the PDF's text into chunks and sends them 20 at a time; the Worker embeds each with Workers AI and stores them in Vectorize; each page is then saved as an image in R2" width="100%"></p>

Asking Aiana a question:

<p align="center"><img src="docs/animations/ask-aiana.svg" alt="Animated diagram: the question is embedded, matched against your documents in Vectorize, combined with your records from D1, and answered by Claude, with the cited page shown from R2" width="100%"></p>

The What's Next forecast, for each service on your schedule:

<p align="center"><img src="docs/animations/forecast.svg" alt="Animated diagram: an oil change every 5,000 miles or 6 months goes from OK to Due soon at 44,000 miles and Overdue at 45,000 miles as the odometer climbs" width="100%"></p>

The website [plays each of these a step at a time](https://ry-ops.github.io/DriveIQ/#forecast), in plainer words.

## Upgrading from v1

v2 is a new app on a new platform. **v1.3.1 is the last Docker release**, still available from [the releases page](https://github.com/ry-ops/DriveIQ/releases/tag/v1.3.1). There's no automatic migration: deploy v2, add your vehicle, re-upload your documents, and re-enter your service history. See [CHANGELOG.md](CHANGELOG.md) for what changed.

## Development

```sh
npm install
npm test            # Worker tests
npm run typecheck   # Worker and UI
npm run build       # UI into dist/
npm run dev         # local Worker + UI (see docs/SETUP.md → Local development)
```

| Folder | What's in it |
|---|---|
| [`src/worker`](src/worker) | The API: login check, records, document search and Aiana |
| [`web/src`](web/src) | The app you see, and the forecast |
| [`migrations`](migrations) | The database tables |
| [`site`](site) | [The website](https://ry-ops.github.io/DriveIQ/), built from this README, the setup guide and the app's own code |

The website needs only Python 3 and Node 22, with nothing to install:

```sh
node site/engine.mjs                                   # copy the forecast and login check out of the app
python3 -m unittest discover -s site -p "test_*.py"    # check it
python3 site/build.py _site                            # build it into _site/
```

Found a bug? [Open an issue](https://github.com/ry-ops/DriveIQ/issues). For a security problem, please [report it privately](SECURITY.md).

## License

[MIT](LICENSE). Made by [ry-ops](https://ry-ops.dev).
