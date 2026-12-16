# tonyscida.com homepage redesign — design

Date: 2026-12-16
Mockups: Claude Design canvas "tonyscida.com redesign" (https://claude.ai/artifact/7KtZAFdCXcerKWQSjBkuFi) — artboards **B · Link-in-bio first** (phone) and **B · Desktop (two-column)**.

## Intent

tonyscida.com is Tony's personal site. It is the link in his social media bios, so it is a jumping-off point to every part of his life: performing, teaching, Fanfare Studio (his communications firm), his blog, photography, and his social accounts. Most visitors arrive from a social app on a phone, curious, and want to get to one specific thing fast.

The current page is a long scroll of equal-weight sections with no way to jump ahead. The redesign makes it a hub: who Tony is at a glance, then one clear tappable card per destination.

## Goals

- Phone first: the full page reads as a "link-in-bio" stack — profile, social icons, then one card per destination — every target at least 44px.
- Desktop: two columns — a profile panel on the left that stays in view (sticky, when the window is at least 680px tall), a grid of destination cards on the right.
- Upcoming performances never show past dates, and the section never vanishes or looks broken when there are no dates.
- Content stays editable the way it is today: `_config.yml` for copy, `_data/*.yml` for performances, social links and the blog post.

## Non-goals

- No link to or mention of Scale Shuffle on the homepage. `scale-shuffle.html` is a TestFlight requirement and stays as is.
- No new pages, no blog on this site, no CMS, no build tooling beyond GitHub Pages' Jekyll.
- No change to `files/resources.json` (served publicly to external apps; must not be touched or deleted).

## Anti-goals (would be a failure even if it works)

- Breaking `/?subject=scale-shuffle#contact` — the Scale Shuffle privacy policy links there, and the dropdown must preselect "Scale Shuffle Feedback".
- Breaking the Formspree contact form.
- A desktop page that is just the phone column floating in empty space.

## Constraints

- Jekyll on GitHub Pages (no custom plugins). Files: `_layouts/front.html`, `_includes/head.html`, `css/main.scss`, `_config.yml`, `_data/performances.yml`, `_data/social.yml`, `_data/blog.yml`; added in this work: `js/home.js`, `_tests/`.
- `site.time` is the build time; the page is only rebuilt on push or by the weekly rebuild workflow.
- `scale-shuffle.html` has its own inline styles and does not use `main.css` — rewriting `main.scss` is safe for it.

## Approaches considered

1. **Refined hub (A)** — keep today's sectioned page, add a quick-link grid and a "next performance" card. Least change, but still a long page.
2. **Link-in-bio first (B)** — profile plus stacked destination cards. **Chosen** by Tony.
3. **Brass & ink editorial (C)** — dark, magazine-style numbered sections. Most distinctive, furthest from the current brand.

For B on desktop: (a) the phone column centered on a wide background, or (b) two columns — sticky profile panel left, card grid right. **Tony chose (b).**

## The design (as decided)

Look: today's palette and type carried over — Fraunces (display) + Outfit (body), forest greens on a pale sage ground (`#eef1ec`), white cards, one dark ink card for performances, Fanfare's gold for its card accent. Rounded cards (18px phone / 24px desktop).

**Left panel / top of phone page** — headshot (round), name, "Musician · Communicator", short bio, "Richmond, Virginia", row of round social icon buttons (from `_data/social.yml`), primary "Send me a message" button → `#contact`.

**Destination cards, in this order:**
1. **Hear me play** (dark card, full width) — upcoming performances. Phone: the next date only, with a link to see all. Desktop: up to three date cards side by side. Each shows date, time, ensemble, optional title, venue/location and an "Info" link when present. Desktop: when fewer than three, a "More dates coming soon — follow along on Instagram" tile fills the gap. Phone and desktop: when none, that tile is the whole card.
2. **Trumpet lessons** → `/?subject=lessons#contact` (preselects "Trumpet Lessons").
3. **Book me for an event** → `/?subject=event#contact` (preselects "Hiring for an Event").
4. **Fanfare Studio** → yourfanfare.com (new tab), with the real Fanfare logo mark.
5. **Latest on the blog** → `_data/blog.yml` post.
6. **Photography** (full width) — thumbnails linking to Glass. Desktop 4 across, phone 3 across.
7. **About** — one paragraph combining today's Music and Fanfare descriptions (links to Richmond Philharmonic and The Hodges Partnership kept).

**Contact** — the existing Formspree form, restyled, at `#contact` below the cards (full width under both columns on desktop). Same fields and options, including "Scale Shuffle Feedback".

**Footer** — © year, Tony Scida.

**Responsive** — one column below 900px (panel on top, not sticky); two columns above, with the panel sticky only when the window is at least 680px tall. Max content width ~1152px.

## Functional fixes included

- **Past performances removed at page load** — each performance carries its date in a `data-date` attribute; `js/home.js` removes (not hides — the CSS counts items with `:nth-child`) any before today (visitor's local date) and shows the fallback tile if none remain. Build-time filtering stays as the first pass. This removes the dependency on scheduled rebuilds.
- **Lessons/event cards preselect the form** — a click sets the dropdown in place, scrolls to the form and focuses Name, without reloading. Their `/?subject=…#contact` href is the fallback (no JS, modifier clicks), and `?subject=` on arrival still preselects (the Scale Shuffle privacy page links to `?subject=scale-shuffle`).
- **Micro.blog icon** replaced (it currently reuses the GitHub logo).
- **favicon.ico 404** — remove the `<link>` to the missing `/favicon.ico` (the SVG favicon stays).
- Respect `prefers-reduced-motion` for any entrance animation.

## Calls made by Claude (Tony to check)

- Copy: the bio, card subtitles ("Beginner–intermediate · Richmond or online", "Weddings, services and recording sessions", "Writing, communications strategy and creative development…") and the combined About paragraph are new wording drawn from today's text. They live in `_config.yml`.
- Photography shows 4 photos (desktop) / 3 (phone) instead of all 10; the rest stay one tap away on Glass.
- "Blog" moves from the social row to its own card; the social row keeps Instagram, LinkedIn, Micro.blog, GitHub.
- The spec lives in `_docs/` so Jekyll doesn't publish it.
- Where this spec and the mockups differ (tagline on phone, generic star vs. real Fanfare logo, no form in mockups, subtitle wording), this spec wins; mockups guide look and spacing only.
- On desktop, when there are more than three upcoming dates, the same "see all" expand-in-place control as phone reveals the rest.
- Photos: keep all 10 in config, ordered with the mockup's picks first (James River, Beale Street, Libby Hill, red truck), and render the first N.
- Add `timezone: America/New_York` to `_config.yml` so the build-time date check doesn't drop a same-evening show.
- `hide_performances: true` keeps working as an override, but shows the "More dates coming soon" tile rather than removing the card.

## Left to the builder

- Exact breakpoints, spacing and type scale within the look above.
- How the performance fallback and "see all" work on phone (expand in place is fine).
- Image sizing/`loading="lazy"`, alt text carried over from today.
- Whether to keep the 10-photo list in `_config.yml`/`_data` and render the first N, or hard-code N.

## Separate from the redesign

GitHub disabled both scheduled workflows (weekly rebuild, blog updater) for 60 days of repo inactivity in August. Re-enabling them is a one-line `gh workflow enable` each; Tony to decide. The client-side date filter above covers performances either way; the blog card still depends on the updater.
