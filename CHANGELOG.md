# Changelog

## [0.0.2] - Unreleased

### Changed

- Built with ssg 0.0.77, pinned in `mise.toml` and in CI with the release
  archive's SHA-256. The 2023 layouts (Shokunin 0.0.20) no longer built.
- New layouts in the shape of an ssg theme (`l90s`), with no CSS framework
  and no third-party script: light and dark colour tokens gated at WCAG
  AAA contrast, a strict Content Security Policy, and every image served
  from cloudcdn.pro.
- Served by Cloudflare Workers static assets (`l90s-preview` on
  workers.dev, `l90s` on l90s.com) instead of GitHub Pages; the 404 page
  answers with a 404 status.
- One URL per page (`/x/`), a sitemap of the indexable pages, `llms.txt`,
  and `security.txt` (RFC 9116) at both paths.
- The privacy policy describes what the site does today: no cookies, no
  analytics, Cloudflare hosting and the Formspree contact form.

### Removed

- Google Analytics, Bootstrap from jsDelivr, the service worker and the
  offline and tags pages (`/offline/` and `/tags/` now redirect to the
  home page in the zone).
- The GitHub Pages workflow and the committed output in `docs/`.

## [0.0.1]

- Licence (Apache-2.0 OR MIT) and the GitHub Pages workflow.
