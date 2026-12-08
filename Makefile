# SPDX-License-Identifier: Apache-2.0 OR MIT
.PHONY: all build serve theme-sync clean help

all: build

help:
	@echo "make build  - build the site into public/ and run every check"
	@echo "make serve  - build, then serve public/ on http://127.0.0.1:8000"
	@echo "make theme-sync THEME_DIR=<ssg-themes>/themes/studio - copy _layouts/ from the theme"
	@echo "make clean  - remove build output"

# ssg is the release pinned in mise.toml (CI installs the same one).
# contrast.py gates the colour tokens (WCAG AAA text, 3:1 UI);
# post-build.py finishes and prunes the output and fails unless ssg's
# quality gate passed; `ssg audit` then checks the final files (WCAG,
# JSON-LD, CSP/SRI, links, metadata, feeds) and check-seo.py the URLs.
build:
	@command -v ssg >/dev/null 2>&1 || { echo "ssg required: mise install (ssg is pinned in mise.toml)"; exit 1; }
	rm -rf public public.build-tmp
	python3 scripts/contrast.py
	ssg build -f ssg.toml -q
	python3 scripts/post-build.py
	ssg audit -o public -f ssg.toml --skip-network
	python3 scripts/check-seo.py public https://l90s.com

serve: build
	python3 -m http.server 8000 --bind 127.0.0.1 --directory public

# The layouts come from the studio theme in ssg-themes.github.io; CI
# fails when _layouts/ differs from the theme at its pinned commit.
theme-sync:
	@test -d "$(THEME_DIR)/_layouts" || { echo "theme not found at $(THEME_DIR) (set THEME_DIR)"; exit 1; }
	rm -rf _layouts
	cp -R "$(THEME_DIR)/_layouts" _layouts
	@git --no-pager diff --stat -- _layouts

clean:
	rm -rf public public.build-tmp .cache
