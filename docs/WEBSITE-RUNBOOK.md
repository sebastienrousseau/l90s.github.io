<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# l90s.com Website Runbook

Domain: l90s.com · Repository: sebastienrousseau/l90s.github.io · Worker: l90s
Last verified: 2026-12-08

Part 2 of `WEBSITE-STANDARD.md`, filled in for this site. Output
directory: `public`. Security contact:
`https://github.com/sebastienrousseau/l90s.github.io/security/advisories/new`.
Policy: <https://github.com/sebastienrousseau/l90s.github.io/security/policy>.
Retired paths: `/offline/` and `/tags/` (the 2023 offline and tags
pages) to `/`, a zone rule.

## 1. Hosting and deploy
- [x] wrangler config: preview and env.production, route l90s.com/*
  (`wrangler.jsonc`: `l90s-preview` on workers.dev, `env.production`
  `l90s` with route `l90s.com/*`, zone_name `l90s.com`).
- [x] not_found_handling 404-page; html_handling auto-trailing-slash
  (`wrangler.jsonc`; `worker/notFound.js` answers `/404` and `/404/`
  with status 404; 2026-12-08 on the preview `/no-such-page`, `/404`
  and `/404/` all 404).
- [x] Deploy workflow: preview on pull requests, production from main
  (`.github/workflows/deploy-cloudflare.yml`: dry run on pull requests,
  preview on `feat/**` pushes, production on `main`; 2026-12-08 the
  push of `feat/v0.0.2` ran Deploy Cloudflare to success and deployed
  the preview).
- [x] Deploy token created by the owner and stored as a secret
  (2026-12-08: the preview deploy authenticated with
  CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID; values never read.
  `gh secret list` not run: gh was unavailable).
- [ ] GitHub Pages kept as fallback until one release has shipped.
  The Pages workflow is removed in 0.0.2, so main deploys only the
  Worker; the last Pages deployment stays configured as the fallback
  until the live domain is verified on the Worker, then the Pages site
  is deleted (`/tmp/l90s.github.io/finish-release.sh`). Pending.

## 2. Cloudflare zone
- [ ] DNSSEC on, DS at registrar, AD returned. Pending: owner zone script
  (2026-12-08 `dig +dnssec l90s.com @1.1.1.1`: no `ad` flag).
- [ ] Apex and www proxied; verification records DNS-only. Pending: owner
  zone script (apex and www resolve to Cloudflare addresses; the record
  types and proxy flags need the API; two google-site-verification TXT
  records exist).
- [x] SPF -all, DMARC reject, null MX, empty DKIM (or real mail records)
  (2026-12-08 `dig`: the domain receives mail on Google Workspace, so
  real records: `v=spf1 include:_spf.google.com -all`; `_dmarc`
  `p=reject; sp=reject; adkim=s; aspf=s`; MX `aspmx.l.google.com` and
  alternates).
- [x] CAA (2026-12-08 `dig CAA l90s.com`: letsencrypt.org, pki.goog,
  ssl.com, digicert.com, comodoca.com, issue and issuewild).
- [ ] Full (strict), TLS >= 1.2, TLS 1.3, Always HTTPS, HTTPS rewrites.
  Pending: owner zone script (2026-12-08 `http://l90s.com/` answers 301
  to https; the other settings need the API).
- [ ] HSTS 12 months, includeSubDomains, preload; preload list submitted.
  Pending: owner zone script.
- [ ] Redirect 1: retired paths (/offline/, /tags/), ordered first.
  Pending: owner zone script (`/tmp/l90s.github.io/zone-l90s.sh`, rule
  A1; 2026-12-08 both still answer 200 from GitHub Pages).
- [ ] Redirect 2: www to apex, one hop, both schemes. Pending: owner zone
  script (2026-12-08 `https://www.l90s.com/about/?q=1` answers 301 to
  `https://l90s.com/`, losing path and query).
- [ ] Redirect 3: /index.html to directory. Pending: owner zone script
  (2026-12-08 `/about/index.html` answers 200 on GitHub Pages and 307 on
  the Worker preview).
- [ ] Redirect 4: trailing slash. Pending: owner zone script (the Worker
  answers 307; the zone rule makes it one 301).
- [ ] Security headers rule, CSP covering every third-party host. Pending:
  owner zone script (each page carries a meta CSP: `img-src 'self'
  https://cloudcdn.pro data:`, `form-action 'self'
  https://formspree.io`; no `_headers` file is published).
- [ ] Cache rule for fingerprinted assets. Pending: owner zone script.
- [ ] WAF managed rules and the scanner/method block rule. Pending: owner
  zone script.
- [ ] Rate limit, log read after one week. Pending: owner zone script.
- [ ] Bot Fight Mode off, no AI-crawler block, Email Obfuscation off.
  Pending: owner zone script.
- [x] security.txt: Contact, Policy, Expires (the site publishes the
  RFC 9116 file at `/.well-known/security.txt` and `/security.txt`:
  Contact GitHub security advisories, Policy `SECURITY.md`, Expires
  2027-12-01, Canonical, Preferred-Languages; 2026-12-08 both paths
  200 on the preview. The live domain had no managed security.txt:
  `/.well-known/security.txt` answered GitHub's 404 page).

## 3. Build
- [x] ssg at the latest release, pinned in mise (2026-12-08 the
  static-site-generator latest release is v0.0.77; `mise.toml` pins
  `cargo:ssg` 0.0.77; CI checks the archive SHA-256
  4e2633b0...5452, matched against the downloaded release asset).
- [x] Post-build script idempotent; drops unpublished outputs
  (`scripts/post-build.py`: a second run leaves the tree hash
  unchanged; drops nested sitemap/rss/robots/manifest copies,
  news-sitemap.xml, CNAME, empty humans.txt, `.meta`, `.ssg-cache`,
  `.ssg-plugin-cache.json`, the agent API and `/404/`; ssg writes no
  `_headers`, `ai-plugin.json` or `mcp.json` for this site).
- [x] No development host in the output (`scripts/check-seo.py` in
  `make build`: 0 problems; 2026-12-08 no `127.0.0.1` or `localhost`
  in the seven preview pages).

## 4. Pages and SEO
- [x] Canonical, og:url, hreflang, sitemap and links use /x/
  (`scripts/check-seo.py`: 0 problems, 2026-12-08).
- [x] Titles <= 60, descriptions 110 to 160, unique (2026-12-08 scan of
  the 7 built pages: titles 21 to 52, descriptions 138 to 150, no
  duplicates).
- [x] One h1 per page (same scan).
- [x] noindex on 404, thank-you and retired pages; not in the sitemap
  (404.html and /thanks/ carry `noindex, follow`; the sitemap lists the
  5 other pages; retired pages redirect).
- [x] JSON-LD valid (`ssg audit` jsonld gate OK).
- [x] llms.txt (written by post-build.py from the sitemap entries).
- [x] Every external link 200; forms post to real endpoints (2026-12-08:
  Cloudflare and Formspree privacy policies, static-site-generator.com,
  the LinkedIn profile and the security policy all 200; the contact
  form posts to `https://formspree.io/f/maygrdva`, which answers 405 to
  GET; no test submission was sent).
- [ ] Image alt, width and height; social cards. Every image has alt,
  width and height and loads from cloudcdn.pro; the social image is the
  512x512 logo icon (`l90s/v1/icons/512x512.png`). Pending: a 1200x630
  card on cloudcdn.pro, and the 2023 banner photographs, which kura.pro
  no longer serves and cloudcdn.pro does not have.

## 5. Search consoles
- [ ] Google Search Console verified; sitemap submitted; old ones removed.
  Pending: owner (two google-site-verification TXT records exist).
- [ ] Bing Webmaster Tools verified; sitemap submitted. Pending: owner.
- [ ] Ahrefs Webmaster Tools verified; site audit run. Pending: owner.
- [ ] Fixed issues sent for validation after the release. Pending: owner.

## 6. Release
- [ ] feat/v<next> pull request, preview checked, merged by the owner.
  feat/v0.0.2. Preview checked 2026-12-08 on
  l90s-preview.team-rousseau-account.workers.dev: `/` 200, the 5 sitemap
  URLs 200, `/thanks/` 200 (noindex), `/no-such-page`, `/404` and
  `/404/` 404 with the site's 404 page, `/about` and `/about/index.html`
  307 to `/about/`, `/CNAME`, `/.ssg-plugin-cache.json`,
  `/about/sitemap.xml` and `/api/agents/index.json` 404, every page
  byte-identical to the local `make build`, no development host, every
  image from cloudcdn.pro. Pending: gh (unavailable 2026-12-08) to open
  the pull request, the theme pin (THEME_SHA), then the merge.

## 7. Verification (live domain, after deploy)
- [ ] Every check in WEBSITE-STANDARD.md section 7 passes. Pending.

## Log
- 2026-12-08: site ported to ssg 0.0.77 and Workers static assets on
  feat/v0.0.2; preview checked; zone checks above read with curl and
  dig. docs.l90s.com and doc.l90s.com have no DNS records (NOERROR, no
  answer); the site has no documentation, so neither host is needed.
