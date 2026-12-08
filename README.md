<!-- markdownlint-disable MD033 MD041 -->

<img
  align="right"
  alt="Logo of L90S"
  height="160"
  src="https://cloudcdn.pro/l90s/v1/logos/l90s.svg"
  width="160"
  />

<!-- markdownlint-enable MD033 MD041 -->

# l90s.com

The source of [l90s.com][00], the website of L90S: fractional CFO services,
part-time financial leadership for startups and emerging businesses that
cannot yet justify a full-time Chief Financial Officer.

## Build

The site is built with [SSG][01] (Shokunin), at the release pinned in
`mise.toml`:

```shell
mise install
make build    # build into public/ and run every check
make serve    # build, then serve on http://127.0.0.1:8000
```

`make build` gates the colour tokens (WCAG AAA contrast), builds with
`ssg`, finishes and prunes the output (`scripts/post-build.py`), then runs
`ssg audit` and the URL checks in `scripts/check-seo.py`.

## Layout

| Path | What it holds |
| --- | --- |
| `_posts/` | The pages, in Markdown with front matter |
| `_layouts/` | The `studio` theme (anonymous; the brand is front matter in `_posts/`); CI fails when it differs from `themes/studio` in [ssg-themes][02] at the pinned commit (`make theme-sync`) |
| `scripts/` | Contrast gate, post-build step, SEO checks |
| `worker/`, `wrangler.jsonc` | The Cloudflare Worker that serves `public/` |
| `docs/WEBSITE-RUNBOOK.md` | The site's checklist against the website standard |

## Deploy

GitHub Actions builds the site and deploys it to Cloudflare Workers static
assets: a dry run on pull requests, the `l90s-preview` Worker on workers.dev
for `feat/**` pushes, and the `l90s` Worker on l90s.com from `main`. Every
image is served from cloudcdn.pro.

## Licence

Dual-licensed under [Apache-2.0](LICENSE-APACHE) or [MIT](LICENSE-MIT), at
your option.

[00]: https://l90s.com "L90S"
[01]: https://static-site-generator.com "SSG, a static site generator written in Rust"
[02]: https://github.com/sebastienrousseau/ssg-themes.github.io "ssg-themes"
