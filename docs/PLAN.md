# How it gets built

Approved by Din on 2026-12-29.

## Approach

`content/resume.yaml` holds every fact. `site/build.py` reads it and writes `site/dist/`, which
Git ignores. The page is plain HTML with rendered pictures.

| Choice | Why | What it costs |
|---|---|---|
| Plain HTML from a small Python script | Nothing on the page needs a framework | We write the template by hand |
| Rendered pictures, not live 3D | It is the look Din approved, and it ran smoothly on his iPhone | Several MB to download |
| Chrome makes the PDF from its own simple layout | Same facts and same tools as the page | Text order and tags need checking each time |
| Vercel for hosting, DNS at Cloudflare | Din chose Vercel on 2026-12-29 | We build and upload from Din's Mac, because the build needs Chrome |

[Typst](https://typst.app/docs/reference/pdf/) would also make a good PDF, but adds a second tool
and layout language.

## Files

- `content/resume.yaml`: the facts, and the story's words.
- `site/`: page and PDF templates, styles, scene script, fonts, build script and tests.
- `design/inspection/`: the approved sketch. It stays as it is. The build takes the rendered
  pictures from its `frames/`.
- `room/`: the room as it is now, with Din's name on the wall. Its pictures go over the sketch's.

## Dependencies

Python with uv, versions locked in `uv.lock`. Jinja2 and PyYAML build the page, and
Playwright prints the PDF with the Chrome already installed. Playwright, Pillow and pypdf test
them.

## Checking

- Compare screenshots of the built page and the sketch at the same scroll positions.
- Change facts in a copy of the resume file and look for them in the built page.
- Check raw source notes never reach the page or `content/resume.yaml`.
- Check overflow, console errors, keyboard, reduced motion and no JavaScript.
- Din checks on his own Mac and iPhone. Only he accepts work.

## Open risks

- Real mobile data is untested until the site is live. Din's iPhone was smooth over Wi-Fi slowed to
  10 Mbit on 2026-12-29.
