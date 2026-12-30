# Gareth Thomas — CV

A CV site built with [Zensical](https://zensical.org/), the modern static site generator from the Material for MkDocs team. Content is authored in Markdown, dependencies are managed with [uv](https://docs.astral.sh/uv/), and the site is published to GitHub Pages via GitHub Actions.

## Structure

- `docs/` — Markdown content (one file per nav page: Home, Experience, Education, Timeline, Community & Talks, Languages)
- `docs/assets/` — downloadable PDFs (CV, thesis, talk slides)
- `zensical.toml` — site config: theme, navigation, palette, extensions
- `pyproject.toml` / `uv.lock` — Python environment, managed by uv

## Local development

```bash
uv sync              # install Zensical and dependencies into .venv
uv run zensical serve # serve the site locally with live reload
uv run zensical build # build the static site into site/
```

## Regenerating the CV PDFs

`docs/assets/gareth-thomas-cv-short.pdf` and `-long.pdf` are generated from the real Markdown content in `docs/` (not hand-authored), so they should be regenerated whenever `index.md`, `experience.md`, `skills.md`, or `education.md` change:

```bash
uv run --extra pdf python scripts/generate_pdfs.py
```

## The SimuCraft pages

`docs/simucraft/` is a static snapshot of the SimuCraft public site (home, IDE, Examples, Languages, Docs and About, in five
languages), linked from Hobbies → Built & Maintain. Zensical copies it as is. It is generated, not hand-edited: run the
`simucraft-marketplace` app locally with `PUBLIC_BASE_URL=https://cityjumper.github.io/cv/simucraft`, then

```bash
uv run --no-project --with beautifulsoup4 python scripts/freeze_simucraft.py
```

The script makes every link relative, drops what needs the live marketplace (search, sign-in, component pages) and adds a
link back to the CV. See its docstring for details.

## Publish on GitHub Pages

The `.github/workflows/deploy-pages.yml` workflow builds the site with uv + Zensical and deploys the `site/` output to GitHub Pages automatically on every push to `main`. In the repository's Settings → Pages, set the source to "GitHub Actions".
