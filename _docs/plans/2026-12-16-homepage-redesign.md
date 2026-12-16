# Homepage Redesign (Link-in-bio, two-column) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild tonyscida.com's homepage as a link-in-bio hub: a profile panel plus one card per destination, stacked on phones and two columns on desktop, with performances that never show past dates.

**Architecture:** Same Jekyll site, same files. `_layouts/front.html` is rewritten for the new structure, content copy moves into new `_config.yml` keys, `css/main.scss` is rewritten for the new look, and a small `js/home.js` (pure functions + thin DOM glue) handles past-date hiding, "see all dates", and `?subject=` preselect. Checks run against the built `_site/index.html` (Python, stdlib only) and the pure JS functions (`node --test`).

**Tech Stack:** Jekyll (GitHub Pages classic build), Liquid, SCSS, vanilla JS, Python 3 stdlib, Node 26 built-in test runner, Playwright (MCP) for visual checks.

**Spec:** `_docs/specs/2026-12-16-homepage-redesign-design.md`. Mockups: Claude Design canvas https://claude.ai/artifact/7KtZAFdCXcerKWQSjBkuFi (artboards "B · Link-in-bio first" and "B · Desktop (two-column)"). Where spec and mockups differ, the spec wins.

## Global Constraints

- GitHub Pages builds with the `github-pages` gem (Jekyll 3.x, Liquid 4, `jekyll-sass-converter` 1.x), not the Gemfile's Jekyll 4: no Sass `@use`/`math.div`, no Liquid features newer than Jekyll 3.10, no plugins.
- Never modify or delete `files/resources.json`. Never modify `scale-shuffle.html`.
- No link to or mention of Scale Shuffle anywhere on the homepage except the existing contact-form option `value="scale-shuffle"` ("Scale Shuffle Feedback").
- `/?subject=scale-shuffle#contact` must preselect "Scale Shuffle Feedback" and land on the form.
- Formspree form: `action="https://formspree.io/f/{{ site.formspree_id }}"`, `method="POST"`, fields `name`, `email`, `interest`, `message`, all required; interest options `lessons`, `event`, `scale-shuffle`, `other` with today's labels.
- Fonts: Fraunces (display) + Outfit (body). Palette: ground `#eef1ec`, cards `#fdfcfa`, ink `#1a2420`, ink-2 `#2a3631`, secondary text `#4a5a54`, primary `#3f5f47`, fern `#9db8a0`, card text on ink `#c9d4cc`, Fanfare gold tint `#fbefd9` / stroke `#a8691d`. Text contrast ≥ 4.5:1.
- Breakpoint: one column below 900px, two columns (360px sticky panel + card grid, 32px gap) at ≥ 900px; content max-width 1152px.
- Touch targets ≥ 44px. Any animation stops under `prefers-reduced-motion: reduce`.
- `_docs/` and `_tests/` are underscore dirs, so Jekyll does not publish them.
- Work on branch `redesign-link-in-bio`, one commit per task, ending with the repo's attribution line.

## Review Focus

1. **A show on today's date** (evening concert, viewed that afternoon) must still be listed — build uses `timezone: America/New_York`; client filter keeps `date == today`. → Task 2 test `keeps_today`.
2. **Zero upcoming performances** (or `hide_performances: true`) → the "Hear me play" card still renders with only the "More dates coming soon" tile. → Task 2 checks `perf_fallback_when_empty`.
3. **More upcoming dates than fit** (phone > 1, desktop > 3) → "See all dates" reveals the rest; with JS off every date is visible. → Task 2 tests `see_all_counts` and check `perf_all_rendered_without_js`.
4. **`?subject=` missing, empty or unknown** → no error, select left on its placeholder; known values preselect. → Task 2 tests `matchSubject_*`.
5. **Long names and narrow phones** (Richmond Brass & Percussion Consort at 320px wide) wrap without horizontal scrolling. → Task 3 browser check `no_overflow_320`.

---

### Task 0: Branch and local build

**Files:** none changed (installs gems locally).

- [ ] **Step 1:** `git switch -c redesign-link-in-bio` from up-to-date `main` (`git pull --ff-only` first).
- [ ] **Step 2:** `bundle install` → completes without error.
- [ ] **Step 3:** `bundle exec jekyll build` → `_site/index.html` exists. This is the baseline; no commit.

### Task 1: Page structure, copy and small fixes

**Files:**
- Modify: `_layouts/front.html` (full rewrite of `<body>`), `_includes/head.html`, `_config.yml`, `_data/social.yml`
- Create: `_tests/check_home.py`

**Interfaces:**
- Produces (`_config.yml`, consumed by layout):
  - `timezone: America/New_York`
  - `hero.description` (kept, used as panel bio), `tagline`, `location` (kept)
  - `cards.lessons: {title: "Trumpet lessons", subtitle: "Beginner–intermediate · Richmond or online", subject: lessons}`
  - `cards.event: {title: "Book me for an event", subtitle: "Weddings, services and recording sessions", subject: event}`
  - `fanfare: {url, title: "Fanfare Studio", subtitle: "Writing, communications strategy and creative development for companies and organizations"}` (replaces old `fanfare.description/services/button_text`)
  - `about` (markdown): "I play trumpet with the [Richmond Philharmonic](https://www.richmondphilharmonic.org) and the Richmond Brass and Percussion Consort, and teach beginner through intermediate students in person around Richmond or online. By day I run [Fanfare Studio](https://yourfanfare.com), a creative communications firm I founded in 2021 after 20+ years in PR, advertising and nonprofit management — including 12 years at [The Hodges Partnership](https://www.hodgespart.com)."
  - `photography: {title, link_text: "More on Glass", link_url, photos: [{src, alt}] }` — all 10 current gallery images with today's alt text, ordered James River (`James-River-Aug-2025-11.jpg`), Beale Street (`Memphis-Dec-2024-3.jpg`), Libby Hill, red truck (`250807000381400033.jpg`), then the rest in today's order. Old `music:` block removed.
- Produces (DOM, consumed by Tasks 2–3): `.page` > `.profile` (aside) + `.cards` (main) ; cards are `.card` with modifiers `.card--perf`, `.card--lessons`, `.card--event`, `.card--fanfare`, `.card--blog`, `.card--photos`; `.about`; `section#contact.contact` holding the form; `footer.footer`. Phone order: profile, perf, lessons, event, fanfare, blog, photos, about, contact. Task 2 fills `.card--perf`.

- [ ] **Step 1: Write `_tests/check_home.py`** — usage `python3 _tests/check_home.py _site/index.html`; stdlib only; prints each failing check name and exits 1 if any fail. Checks for this task:
  - `profile_present`: one `<aside class="profile">` containing an `<h1>` "Tony Scida", the tagline, `/img/headshot.jpg`, and `<a href="#contact">` "Send me a message".
  - `social_row`: links named Instagram, LinkedIn, Micro.blog, GitHub (each with `aria-label`), no "Blog" entry; Micro.blog's SVG differs from GitHub's.
  - `lessons_link`: `.card--lessons` href is `/?subject=lessons#contact`; `event_link`: `.card--event` href `/?subject=event#contact`.
  - `fanfare_link`: href `https://yourfanfare.com`, `target="_blank"`, `rel` contains `noopener`, contains the Fanfare logo `<svg>` (gradient id `fanfare-gradient`).
  - `blog_card`: href and title equal `_data/blog.yml`.
  - `photos_card`: exactly 4 `<img>` in `.card--photos`, first src ends `James-River-Aug-2025-11.jpg`, each has non-empty `alt` and `loading="lazy"`; link to `https://glass.photo/tonyskyday`.
  - `about_links`: `.about` links to richmondphilharmonic.org and hodgespart.com.
  - `contact_form`: form action ends `/f/mykwgeyo`, method POST, required fields `name`, `email`, `interest`, `message`, options `lessons`, `event`, `scale-shuffle`, `other`.
  - `no_scale_shuffle_link`: no `href` containing `scale-shuffle`.
  - `no_favicon_ico`: no reference to `favicon.ico`.
- [ ] **Step 2:** `bundle exec jekyll build && python3 _tests/check_home.py _site/index.html` → FAIL (most checks).
- [ ] **Step 3:** Update `_config.yml` per Interfaces; replace the Blog entry and the Micro.blog icon in `_data/social.yml` (Micro.blog: a speech-bubble glyph, 18px, `fill` or `stroke` `currentColor`); remove the `favicon.ico` `<link>` from `_includes/head.html`; rewrite `front.html` body to the DOM above. Keep the `?subject=` script for now (Task 2 replaces it). Leave `.card--perf` as an empty shell with heading "Hear me play".
- [ ] **Step 4:** Build and run checks → all Task 1 checks PASS.
- [ ] **Step 5:** Commit `Restructure homepage as link-in-bio hub`.

### Task 2: Performances card and homepage script

**Files:**
- Create: `js/home.js`, `_tests/home.test.js`
- Modify: `_layouts/front.html` (`.card--perf` contents, script tags), `_tests/check_home.py`

**Interfaces:**
- Consumes: `.card--perf`, `select#interest`, `section#contact` from Task 1; `site.data.performances` (`date`, `time`, `ensemble`, optional `title`, `venue`, optional `location`, optional `link`); `site.hide_performances`.
- Produces (`js/home.js`, classic script, ends with `if (typeof module !== 'undefined') module.exports = { localISODate, upcomingIndexes, seeAllNeeded, matchSubject };`):
  - `localISODate(now: Date) -> string` — `YYYY-MM-DD` in the visitor's local time.
  - `upcomingIndexes(dates: string[], today: string) -> number[]` — indexes with `date >= today`, original order.
  - `seeAllNeeded(count: number) -> {phone: boolean, desktop: boolean}` — `phone: count > 1`, `desktop: count > 3`.
  - `matchSubject(search: string, values: string[]) -> number` — index of the `subject` query value in `values`, else `-1`.
  - DOM glue on `DOMContentLoaded`: hide `.perf-item` whose `data-date` is past; if none remain, show `.perf-fallback` alone; set `data-collapsed` on `.perf-list` and unhide `.perf-more` button per `seeAllNeeded` (classes `has-more-phone` / `has-more-desktop` on `.card--perf`); button removes `data-collapsed` and hides itself; on a subject match set `select#interest`, then scroll `#contact` into view and focus `#name`.
- Produces (DOM, for Task 3 CSS): `.card--perf` > `h2` "Hear me play" + `.perf-list` > `.perf-item[data-date="YYYY-MM-DD"]` (date line "Mon · Dec 22 · 7:00 PM" built from `date | date: "%a · %b %-d"` + `time`; ensemble; optional title; venue + location; optional `a.perf-info` "Info") + `.perf-fallback` "More dates coming soon — follow along on Instagram" (Instagram linked from `_data/social.yml`) + `button.perf-more[hidden]` "See all dates".

- [ ] **Step 1: Write `_tests/home.test.js`** (node:test + node:assert, `require('../js/home.js')`):
  - `keeps_today`: `upcomingIndexes(['2026-12-15','2026-12-16','2026-12-22'], '2026-12-16')` → `[1, 2]`.
  - `drops_all_past`: all before today → `[]`; `empty_input` → `[]`.
  - `localISODate_pads`: `localISODate(new Date(2026, 0, 5, 23, 30))` → `'2026-01-05'`.
  - `see_all_counts`: `seeAllNeeded(1)` → `{phone:false, desktop:false}`; `(2)` → `{phone:true, desktop:false}`; `(4)` → `{phone:true, desktop:true}`.
  - `matchSubject_known`: `('?subject=scale-shuffle', ['', 'lessons','event','scale-shuffle','other'])` → `3`; `matchSubject_unknown` `('?subject=nope', …)` → `-1`; `matchSubject_missing` `('', …)` and `('?subject=', …)` → `-1`.
- [ ] **Step 2:** `node --test _tests/` → FAIL (module missing).
- [ ] **Step 3:** Implement `js/home.js` per Interfaces; load it with `<script src="/js/home.js" defer></script>` and delete the old inline subject script.
- [ ] **Step 4:** `node --test _tests/` → PASS.
- [ ] **Step 5: Add to `check_home.py`:** `perf_items_have_dates` (every `.perf-item` has `data-date` matching `\d{4}-\d{2}-\d{2}`, sorted ascending); `perf_all_rendered_without_js` (count of `.perf-item` equals the count of performances with date ≥ build date and no item is hidden in markup); `perf_fallback_present` (`.perf-fallback` always in markup); `perf_fallback_when_empty` (run against a build with `hide_performances: true` passed via a temporary `--config _config.yml,_tests/hide_perf.yml` → zero `.perf-item`, card and fallback present). Create `_tests/hide_perf.yml` containing `hide_performances: true`.
- [ ] **Step 6:** Implement the Liquid in `.card--perf` (build-time filter as today, using `site.time` with the configured timezone; `hide_performances` yields an empty list rather than removing the card). Build both configs and run checks → PASS.
- [ ] **Step 7:** Commit `Add performances card with client-side past-date filter`.

### Task 3: Stylesheet

**Files:**
- Modify: `css/main.scss` (full rewrite; keep front matter `---\n---` and `@charset`)

**Interfaces:**
- Consumes: every class named in Tasks 1–2.

- [ ] **Step 1:** Rewrite `css/main.scss` to match the mockups' look within Global Constraints: phone stack (20px side padding, 12px card gap, 18px card radius, round 112px headshot centered); ≥ 900px two columns with `.profile` `position: sticky; top: 32px`, `.cards` a 2-column grid where `.card--perf`, `.card--photos`, `.about` span both columns, 24px radius, 148px headshot; `.card--perf` dark ink with `.perf-list` 1 column on phone / 3 columns on desktop; collapsed rules `.perf-list[data-collapsed] .perf-item:nth-child(n+2)` hidden below 900px and `:nth-child(n+4)` at ≥ 900px; `.perf-more` shown only when the matching `has-more-*` class is present for that width; 4th photo hidden below 900px (3-across grid); contact section full width under both columns; focus-visible outlines on all links/buttons/inputs; reduced-motion rule.
- [ ] **Step 2:** `bundle exec jekyll build`, then serve `_site` locally (`python3 -m http.server 4000 -d _site`, background) → page loads with no console errors.
- [ ] **Step 3: Browser checks (Playwright MCP)** at 390×844, 1280×900 and 320×640:
  - `matches_mockup`: full-page screenshots at 390 and 1280 read side-by-side with the two mockup artboards — same order, hierarchy and colors.
  - `no_overflow_320`: `document.documentElement.scrollWidth <= window.innerWidth` at 320 and 390.
  - `sticky_panel`: at 1280, after `scrollTo(0, 800)` the `.profile` `getBoundingClientRect().top` ≈ 32.
  - `subject_preselect`: `/?subject=scale-shuffle#contact` → `#interest` value `scale-shuffle`, `#name` focused; `/?subject=lessons` → `lessons`.
  - `see_all`: with `_data/performances.yml` temporarily holding 5 future dates (revert after), phone shows 1 + "See all dates", desktop 3 + button; clicking reveals all 5.
- [ ] **Step 4:** Fix anything that failed; re-run Step 3 → all pass. Stop the local server; close the browser.
- [ ] **Step 5:** Commit `Restyle homepage for link-in-bio design`.

### Task 4: Final verification and handoff

- [ ] **Step 1:** `git status` shows no changes to `files/resources.json` or `scale-shuffle.html` (`git diff main --stat` lists only planned files).
- [ ] **Step 2:** `bundle exec jekyll build && python3 _tests/check_home.py _site/index.html && node --test _tests/` → all PASS.
- [ ] **Step 3:** Report to Tony with before/after screenshots and the branch name; push and open a PR only when he asks.
