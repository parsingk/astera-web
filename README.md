# Astera website

Astera's promotional website at [astera.run](https://astera.run), with dark and light themes, original product imagery, and English and Korean copy. Plain HTML, CSS, and JavaScript; no package installation or runtime build step.

## Preview

From `D:\parsingk\astera-web`:

```powershell
python -m http.server 5173 --bind 127.0.0.1
```

Open http://127.0.0.1:5173. `index.html` can also be opened directly for a basic offline preview.

Direct previews: [dark](http://127.0.0.1:5173/?theme=dark) and [light](http://127.0.0.1:5173/?theme=light). The header and footer theme buttons update the URL, so the selected theme survives a reload and can be shared as a link. Without a theme parameter, the page and design review open in dark mode. Only `?theme=light` explicitly selects light mode.

[Design review](http://127.0.0.1:5173/design/review.html) offers 1440, 768, 390, and 320px viewports plus layout and interaction checks. This review page needs the HTTP server. Saved previews: [desktop](design/desktop.png) and [mobile](design/mobile-review.png).

Run `node design/downloads.test.cjs` to check OS-specific installer selection, fallback behavior, and the download buttons on both pages.

The review page also has Light/Dark controls. [Open the dark review](http://127.0.0.1:5173/design/review.html?theme=dark). Dark captures: [desktop](design/dark-desktop.png), [mobile](design/dark-mobile-review.png), and [features](design/dark-features-review.png).

The latest hero uses a near-black sky, soft nebula light, and small glowing stars. On devices with a fine pointer, the background layers follow the pointer at different depths and settle back when it leaves. The entrance animation finishes within five seconds; touch and reduced-motion preferences keep the scene still. It uses CSS, a local SVG, and `hero.js`, with no animation library or continuous JavaScript render loop. Latest captures: [space desktop](design/space-desktop.png), [mobile](design/space-mobile-review.png), [light theme](design/space-light-review.png).

## Languages

The first visit follows the browser's primary language: Korean for `ko`/`ko-KR`, English otherwise. The header and footer offer **한국어 / English** controls. Explicit URL language takes priority over a saved selection, followed by the browser language.

- [Korean home](http://127.0.0.1:5173/index.ko.html) · [Korean Guide](http://127.0.0.1:5173/guide.ko.html)
- [English home](http://127.0.0.1:5173/) · [English Guide](http://127.0.0.1:5173/guide.html)

Switching keeps the theme and URL anchor. On the English pages, it also keeps the reading position; switching from a static Korean page opens the corresponding English section. A manual selection is saved locally; when storage is blocked, switching and links still preserve the language through the URL. Browser tab titles, descriptions, image alternatives, and media controls are translated along with the body copy. Large display headings, the main feature-card titles, and the header navigation (including its mobile menu and Download button) stay in English in both languages; smaller instructional headings follow the selected language. The language controls still show the language you can switch to. Existing product screenshots and recordings retain their original content.

English stays in `index.html` and `guide.html`; `data-i18n` keys connect it to the bundled `locales/ko.js` catalog. `language.js` applies the catalog and handles preference selection. Dynamic labels in `main.js` use `siteI18n.text`. No translation service or runtime dependency is required.

For search crawlers and direct Korean links, `index.ko.html` and `guide.ko.html` contain the translated text in the HTML itself. Generate them after editing either English page or `locales/ko.js`:

```powershell
python tools/build_locales.py
python tools/build_locales.py --check
```

The generated pages keep the same interactive design. Their language switch links back to the English page; the English pages still choose the browser language on a first visit. Canonical URLs, `hreflang`, and the sitemap connect the public pages; `tools/build_pages.py` writes the sitemap (see Search pages below). `robots.txt` allows all search and AI crawlers to fetch them. The design review is excluded from indexing. Search engines determine whether and when to index the site.

Run `python -m unittest discover -s design -p 'test_search.py' -v` to check these search signals, alongside the download-routing test above.

## Search pages

Search landing pages (for example `/claude-code/`) and `404.html` are generated from `content/pages.json` and the page bodies in `content/<locale>/`. The same script writes `sitemap.xml` from that registry, using each page's `lastContentModified` date, so change that date only when a page's content changes. After editing the registry or a page body:

```powershell
python tools/build_pages.py
python tools/build_pages.py --check
python tools/validate_seo.py
```

`validate_seo.py` reads the files GitHub Pages publishes and checks titles, descriptions, canonical URLs, reciprocal `hreflang`, Open Graph images and alt text, JSON-LD, the sitemap, `robots.txt`, the 404 page, image sizes, and every internal link and anchor. GitHub Pages builds this repository with Jekyll; `_config.yml` keeps `README.md`, `docs/`, `tools/`, `content/`, and the test scripts off the public site. The audit and operating notes are in [docs/seo/](docs/seo/).

The design review includes Korean/English controls and **Check languages**. All 38 language checks passed, covering language selection, translated copy, English display headings, navigation, and storage restrictions. The bilingual layout review passed all 32 combinations (two pages × two languages × two themes × four widths); the interaction review passed 26 home / 30 Guide checks per language, including the hero's pointer response and reset. Earlier Korean captures, before the English-only header and inline GIFs: [home](design/ko-desktop.png), [Guide](design/ko-guide.png).

## Plugin pages

`/plugins/` (English and Korean) and one English page per plugin are built from a snapshot of Astera's official plugin catalog, `content/plugins/snapshot.json`, never from the signed index itself. The snapshot is written by Astera, which verifies the catalog with the keys built into the app as it does before an install. With no snapshot, one that lists no plugin, or one of another catalog than the official one, the build adds no plugin page, sitemap entry or link; that is the case while the official catalog has no plugin. A plugin whose every version is revoked gets no page; a revoked version is shown only in a changelog, marked.

To publish the plugin pages, or refresh them:

```powershell
astera plugins registry-snapshot --out content/plugins/snapshot.json
python tools/check_plugins_snapshot.py
python tools/build_pages.py
python tools/build_pages.py --check
python tools/validate_seo.py
python -m unittest discover -s design -p 'test_plugins.py' -v
```

Run them with an Astera that has the `registry-snapshot` command. The snapshot's screenshots go in `content/plugins/screenshots/`, which the command marks as its own and replaces each time (it refuses a `screenshots` folder it did not write); the build copies them beside each plugin's page. Review the changed pages, commit, and push: a push to `main` goes live.

When a new snapshot cannot be taken right after a revocation, take the plugin pages down instead: delete `content/plugins/snapshot.json` and its `screenshots` folder, build, and push.

Refresh the pages after every signing run of the catalog (at least every 180 days, before the index expires) and right after a revocation is signed, the same way. `check_plugins_snapshot.py` fails when the live index is not the one the snapshot was taken from, when the snapshot is not of the official catalog, and when the live index cannot be read. A build with a snapshot past its `expires` (to the second, in UTC) leaves the plugin pages out, removes the ones built before, and says why; a published page read after `expires` hides its install steps and says to check the catalog in Astera (`plugins.js`). With scripts off, every page still says when it was verified and until when.

## Included

- Bilingual [Astera 1.5.9 guide](http://127.0.0.1:5173/guide.html#development-preview): the [Git panel](http://127.0.0.1:5173/guide.html#git) that follows agents’ changes, staging by file, hunk, or line, commits, Fetch, Pull, and Push, [merges, rebases, and conflicts](http://127.0.0.1:5173/guide.html#git-merge), stashes, [search, file history, and compare](http://127.0.0.1:5173/guide.html#git-history), blame, interactive rebase, remotes, submodules, and Git-flow, with the note for updating a Mac from 1.5.7. The home page and feature index link to the guide and the [public release](https://github.com/parsingk/Astera/releases/tag/v1.5.9).
- Astera 1.5.8 features in their Guide sections: [Settings → Plugins](http://127.0.0.1:5173/guide.html#plugins) in four tabs, a catalog plugin’s details in a dialog, the left rail’s plugins chosen and ordered, and [plugin icons](http://127.0.0.1:5173/guide.html#plugin-panels).
- Astera 1.5.7 features in their Guide sections: the official plugins and catalog, [updates you can undo](http://127.0.0.1:5173/guide.html#plugin-updates), revocations and Safe Mode, plugin panels, [tools for agents](http://127.0.0.1:5173/guide.html#plugin-agent-tools), pending and could-not-tell [checks](http://127.0.0.1:5173/guide.html#completion-plugins), [OpenCode workers](http://127.0.0.1:5173/guide.html#acp-workers), and [writing a plugin](http://127.0.0.1:5173/guide.html#plugin-authoring).
- Astera 1.5.6 features in their Guide sections: [workspace search and layouts](http://127.0.0.1:5173/guide.html#workspace-search), the [Tests tab](http://127.0.0.1:5173/guide.html#tests-tab) and [Problems](http://127.0.0.1:5173/guide.html#problems), [review on the diff](http://127.0.0.1:5173/guide.html#review-on-diff), and [plugin panels](http://127.0.0.1:5173/guide.html#plugin-panels).
- Astera 1.5.1–1.5.5 additions in both Guide languages: [shared Claude Code plugins](http://127.0.0.1:5173/guide.html#shared-plugins) for Claude and Codex accounts, the [Run report](http://127.0.0.1:5173/guide.html#run-report) with its pull request comment and Slack post, [external reviewers](http://127.0.0.1:5173/guide.html#reviewers) over ACP, Claude Code's [Windows shell in Codex's sandbox](http://127.0.0.1:5173/guide.html#sandbox-windows-claude), [Kubernetes](http://127.0.0.1:5173/guide.html#kubernetes) manifests and the live cluster view, and [pasting copied files as paths](http://127.0.0.1:5173/guide.html#paste-paths). The home Sandbox card reflects the Windows change.
- Astera 1.5.0 [agent setup and controls](http://127.0.0.1:5173/#agent-control), with bilingual guides for [shared MCP & Skills](http://127.0.0.1:5173/guide.html#mcp-skills), [agent profiles](http://127.0.0.1:5173/guide.html#agent-profiles), [Observe, Enforce, and Credentials](http://127.0.0.1:5173/guide.html#security-access), [sandbox coverage](http://127.0.0.1:5173/guide.html#sandbox), and [Findings](http://127.0.0.1:5173/guide.html#findings). Remote Runtime covers setup reports, expected extensions, controller identity, and pausing scheduled Jobs on unpairing. Jobs includes token totals and Audit Logs; sessions and settings cover the release's input and configuration fixes.
- Bilingual [GitHub lifecycle guide](http://127.0.0.1:5173/guide.html#github-lifecycle) and [landing overview](http://127.0.0.1:5173/#github-lifecycle): opt-in Jobs that push, open or bind draft PRs, follow CI, repair code failures, rerun infrastructure failures, ask for decisions, and obtain a second agent's review. Merge-ready tracks the current PR head and can be withdrawn; the user merges. Includes Settings → GitHub, CLI/MCP/SDK access, reconvergence, and Remote Runtime conditions. The sessions guide covers automatic tab closure for agent-started sessions.
- Bilingual [plugin guide](http://127.0.0.1:5173/guide.html#plugins) for folder/npm installation, permissions, settings, secrets, logs, and event/notification providers; [SDK and events](http://127.0.0.1:5173/guide.html#sdk) for Node.js integrations on the local Host.
- [Jobs from issues](http://127.0.0.1:5173/guide.html#job-sources) through the source picker, CLI, and MCP, with GitHub and plugin source requirements. [Plugin completion checks](http://127.0.0.1:5173/guide.html#completion-plugins) covers Task attachment, findings, repair, unavailable-check decisions, and Runtime installation. The workspace guide also covers terminal file/folder links.
- [Remote Runtime overview](http://127.0.0.1:5173/#remote-runtime) and bilingual [setup guide](http://127.0.0.1:5173/guide.html#remote-runtime): Settings-based pairing and revocation, remote Jobs and sessions, CLI/MCP targeting, and Host scheduling and restart conditions.
- [Creative Hub](http://127.0.0.1:5173/guide.html#creative-hub) for Higgsfield accounts, credits, workspaces, and user-chosen switching; [media viewer](http://127.0.0.1:5173/guide.html#media-viewer) and [agent app workspace](http://127.0.0.1:5173/guide.html#agent-app) explanations. Jobs covers git changes/diffs, and Host covers recovery without the app open.
- Headless CLI overview and bilingual [CLI guide](http://127.0.0.1:5173/guide.html#headless-cli): command installation, Host capabilities, sessions, skill-planned Jobs, progress and checks, user questions, and script exit codes. The guide explains setup, scheduling limits, and Host requirements.
- Bilingual [MCP overview](http://127.0.0.1:5173/#mcp) and [connection guide](http://127.0.0.1:5173/guide.html#mcp): local client registration, Jobs and checks, optional session and GitHub access, How It Works records, and token-protected HTTP for other devices. The guide states the access defaults and network limits.
- Responsive landing page with real Astera screenshots and original icon.
- Product emphasis backed by the app's implementation: Smart Resume checkpoints, the Jobs dependency graph, `/astera-orchestration`, and local Host session continuity. The [positioning notes](docs/product-positioning.md) record sources and the limits of each claim.
- A [Guide](http://127.0.0.1:5173/guide.html) covering the first session, Terminal/Chat, history, account rolling, scheduling, Slack, Jobs, How It Works, workspace tools, and settings. Includes a responsive table of contents and the existing product demos.
- Terminal-first product preview with a Chat/Terminal switch and an enlarged screenshot dialog.
- Inline account rolling, scheduling, and Jobs GIF recordings from the app README, shown in the matching home cards and Guide sections. Every demo button opens its full video and starts playback immediately, with native controls available. GIFs load lazily; reduced-motion preferences select a still frame instead.
- FAQ, mobile navigation, and synchronized header/footer theme controls.
- Local fonts and media. Download buttons query the official GitHub release API for the latest installer.
- Download buttons that select the latest Windows installer, macOS disk image, or Linux AppImage from the official Astera GitHub release, plus documentation links to the repository.

The main navigation and footer link to the Guide. Moving between the landing page and Guide keeps the selected theme and language. The design review has Home/Guide controls for checking both pages at the same viewport sizes. Smart Resume, How It Works, and Agent browser have no experimental badge; the Guide explains how to enable each feature.

The 2026-11-02 update checks Astera's v1.4.16 and v1.5.0 release notes, CLI definitions, Remote Runtime documentation, SDK, and Settings labels at local `main` HEAD `231e23f7`. It keeps the existing design and locale generator. Search/download checks, generated-page consistency, translation keys, IDs, anchors, Guide section order, command parity, and JavaScript syntax passed. The Astera browser loaded the Korean Guide and followed its new MCP & Skills contents link with no console errors. One font request reported `ERR_CACHE_MISS`; screenshot capture failed with a five-second paint timeout, so visual and responsive checks remain unverified. No app release, push, or deployment was performed. See the [dated source notes](docs/product-positioning.md).

The 2026-11-24 update checks Astera's v1.5.1 through v1.5.5 release notes, Jobs guide, CLI reference, usage guide, and English and Korean UI strings at local `develop` HEAD `1a8ec227`, which `origin/main` contains. It adds the External reviewers and Kubernetes Guide sections and corrects the earlier statement that Claude Code's shell is unrestricted on Windows. The new Korean copy was polished with the humanize-korean skill (structural gate passed at a 0.5% change rate), then checked against the English for matching links, code, and emphasis. Locale generation, search/download checks, translation keys, IDs, anchors, tag balance, JavaScript syntax, and whitespace passed. The Astera browser loaded both Guides and both home pages with no console errors; one font request reported `ERR_CACHE_MISS`. Screenshot attempts got no answer from the app within 15 seconds, so visual and responsive checks remain unverified. No push or deployment was performed. See the [dated source notes](docs/product-positioning.md).

The 2026-11-25 search update adds eight English pages and their Korean versions under `/ko/`: Claude Code and Codex landing pages, agent orchestration, Smart Resume, and GitHub issue-to-PR feature pages, a Claude Code usage-limit guide, and comparisons with Orca and Paseo. Astera claims come from the v1.5.5 guide and README; provider limits and terms from Anthropic's and OpenAI's own pages; competitor facts only from each product's own site and repository, all checked that day. The usage-limit guide links the providers' rules on multiple accounts and does not present account rolling as a way around limits. The Guide's Smart Resume setting path was corrected to Settings → Agents. Korean copy was polished with humanize-korean (light route; all three batches passed the structural gate at 0.2–0.4%) and keeps the English pages' markup structure. `validate_seo.py` passed (22 pages, 1,499 internal links and anchors), and so did a check that breaks the site 14 ways on purpose. The search and download tests and locale generation also passed, as did all 28 external links in the new pages. A Playwright pass covered every page at 320, 390, 768, and 1440px in both themes with no console errors, broken images, or horizontal overflow; with JavaScript off, every new page shows its content and download link. The existing design review's language suite reports one failure that predates this update: four Guide navigation labels are intentionally English in Korean. No push or deployment was performed. See [docs/seo/](docs/seo/).

The second 2026-11-25 search update (Phase 4, first part) adds four feature pages (headless CLI, MCP, Remote Runtime, and audit logs with the sandbox), comparisons with Conductor and Paradev, and two list pages, `/features/` and `/alternatives/`, each with a Korean version. Paradev is the product formerly called Superset, so its comparison lives at `/alternatives/paradev/`. Pages with `"kind": "hub"` in `content/pages.json` list the published pages under their path automatically, and breadcrumbs and footers link to them. Feature claims come from the v1.5.5 guide and reference docs; competitor facts only from each product's own site, docs, changelog, and repository. The update also fixes a Phase 2 layout bug where setup-step numbers covered the step titles. `validate_seo.py` passed (38 pages, 2,723 internal links and anchors), as did all 30 external links, and a Playwright pass of every page at four widths (188 runs) found no console errors or overflow. Korean copy was polished with humanize-korean (light route; gates passed at 0.4–0.6%). No push or deployment was performed.

The 2026-12-01 update re-checks the comparison and feature pages, in both languages, against Astera 1.5.6 (the release notes and source at tag `v1.5.6`, `60c8ec44`). On the Astera side, an ACP agent registered as a reviewer can now also work a Task in place of an account, Astera plugins add panels, sidebar views, status bar items, and themes and install from a signed catalog, repair after a failed check is described as optional (Auto-fix is off by default), and the agent orchestration page shows which agent attempt changed each file. The sandbox page adds that external agents run outside any sandbox, so sandboxed work never goes to one; its coverage table, the CLI exit codes, and the other pages' claims held. The competitor columns were re-checked the same day against each product's own sources: Orca 1.4.284 (Windows on Arm; the plugin and bot claims now say only what the sources say), Paseo 0.18.2 (no change), Paradev desktop 2.0.13 (included GB-hours, the shared ports and network of worktrees), and Conductor 0.101.0 (no chip detail, the iOS app is an experimental remote control and the cloud mobile app is still coming, no skills claim). Four research agents read the sources first; every changed claim was then read again in the source before it went in, and two of their suggested changes were dropped because the sources backed the existing text. The Claude Code page no longer tells people to clear the macOS quarantine flag, as 1.5.6 is signed and notarized. The usage-limit guide's provider facts keep their 2026-11-25 check. `build_pages.py --check` and `validate_seo.py` passed (38 pages, 2,753 internal links and anchors). No screenshots were taken. Pushed to `main` for GitHub Pages.

The 2026-10-16 follow-up checks Astera v1.4.14 at `58c2893c`, matching the freshly fetched `origin/develop`. It adds finding limits/counts, event payload details, provider helpers and cancellation, notification catch-up/expiry, log limits, and the macOS manual-install action to both Guide languages. The [dated source notes](docs/product-positioning.md) distinguish these Guide updates from internal performance fixes.

The 2026-10-15 Guide update was checked against local Astera `develop` at `0cb5d195`, including the plugin, SDK, source picker, and completion-check changes planned for the next main release. At the user's direction, these are documented as regular features with main-branch reference links. The implementation references and verification results are in the [dated source notes](docs/product-positioning.md).

The 2026-10-12 feature update was checked against local Astera `develop` at `20965bed` (v1.4.11). It adds Remote Runtime, Creative Hub, media viewing, Run diffs, Host recovery, and agent workspace/feature introductions in both languages. It qualifies the older local Host scheduling advice: enabling Remote keeps that Host running for future Jobs and questions, while the Runtime machine must remain awake. See the [dated source and verification notes](docs/product-positioning.md) for the evidence and checks.

The 2026-10-03 MCP update was checked against local Astera `develop` at `ff9b3e78`: `docs/mcp.md`, MCP registration and access code, and the Settings UI. It also updates the How It Works explanation for Host-managed Jobs. See the [dated source and verification notes](docs/product-positioning.md) for its checks. The earlier 2026-09-30 CLI update was checked against `fd48e939`: **Settings → CLI**, Windows user PATH registration, Terminal/Chat sessions, Chat permissions, skill installation, Job questions, and Host replacement after an incompatible update. All 29 command examples matched the source's command and option definitions. Search/download checks, generated Korean pages, and 38 browser language checks passed. The 16 layout combinations checked (Home/Guide × English/Korean × dark/light × 1440/320px) had no page-wide overflow, broken images, or missing anchors; long Guide commands scroll inside their code blocks. Those checks did not launch agent sessions or Jobs.

The earlier product-emphasis update added dedicated Smart Resume, orchestration-skill, and Host guides, and moved Optional features into the Work with Astera group. Its 38 browser language checks and static reference/translation checks passed. At that stage, the full layout rerun stopped at a 30-second browser-helper timeout and final visual captures were unavailable. The dated CLI verification above records the current checks.

Initial Guide validation: 30 interaction checks passed; the landing page passed 22. Both pages were checked at 1440, 768, 390, and 320px in both themes. Saved images are from earlier landing-page iterations; a Guide capture was unavailable because the agent browser did not paint within its screenshot timeout.

Before localization, the expanded Guide passed all eight layout checks on 2026-09-22, with no overflow, missing images, or broken anchors. Background rendering limited some dynamic checks at that stage; see [design direction](docs/design-direction.md) for that history. The bilingual review above supersedes those results.

The [feature coverage review](docs/design-direction.md#기능-가이드-보강과-누락-검토--2026-09-22) maps the app's documented features to Guide sections. The How It Works walkthrough GIF and the existing Jobs GIF are included in the **Astera app README**, at `D:\parsingk\astera\README.md`.

The product screenshots are unchanged originals. Feature diagrams illustrate behavior; they are not screenshots. Download buttons read the latest GitHub release and link straight to the installer for the visitor’s OS. If the release cannot be checked or no matching file is available, they open the release page for manual selection. Linux defaults to the x86_64 AppImage. GitHub Pages serves the plain static files at `astera.run`.

See [design direction](docs/design-direction.md) for reference research, content boundaries, and review criteria.

The 2026-10-20 v1.4.15 update uses the app's release notes, README, and Jobs guide at local HEAD `ceda8763`. Search and download checks, locale generation, translation keys, anchors, Guide section order, command parity, JavaScript syntax, and whitespace checks passed. Astera's browser reported no console or network errors on all four changed pages in the final read-through. Screenshot capture timed out; the coordinator took ownership of screenshots before the local commit. No publishing or push was performed.

## Asset provenance

Images, the icon, and videos were copied from `D:\parsingk\astera`. The original `rolling-demo.gif`, `schedule-demo.gif`, and `jobs-demo.gif` are unchanged copies of the recordings embedded in the app README. Each matching `*-demo-still.png` is its unmodified first frame, extracted for reduced-motion display. Public Sans was copied from the app's bundled fonts, with its OFL license in `assets/fonts/PublicSans-LICENSE.txt`.

`assets/starfield.svg` is an original vector illustration of stars created for this website; the surrounding nebula is drawn with CSS gradients.
