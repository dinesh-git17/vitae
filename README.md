# dineshd.cv

My resume, with a small robot that says it's done too soon.

[![A desk at dusk under a red streetcar sign that says Dinesh Dawonauth. A small red and cream robot raises one arm, and the sign on its head says done.](room/frames/wide/000.webp)](https://dineshd.cv)

**[Open dineshd.cv](https://dineshd.cv)** or [read the one-page PDF](https://dineshd.cv/Dinesh-Dawonauth-Resume.pdf).

I'm Dinesh Dawonauth, a machine learning engineer in Toronto. I test AI agents that write software
and then say it's done. The page tells that story as you scroll around my desk. The robot says it's
done, fails its check, fixes what it missed and gets checked again. My work history is underneath.

## How it works

- **One file holds the facts.** [`content/resume.yaml`](content/resume.yaml) builds the page, the PDF
  and the contact card. Change a job title there and it changes in all three.
- **The room is made in code.** A Python script models it in Blender. No downloaded models.
- **The camera move is 167 pictures.** A small file says how each point travels from one picture to
  the next, so the browser can draw the views in between with WebGL.
- **You keep control of the scroll.** With reduced motion, no JavaScript or no WebGL 2, you get still
  pictures and the same words.
- **It's about 6.9 MB on a phone.** A test fails if that goes over 7.

## Build it

You need [uv](https://docs.astral.sh/uv/) and Google Chrome.

```bash
uv run site/build.py
python3 -m http.server 8792 --bind 127.0.0.1 --directory site/dist
```

Then open http://127.0.0.1:8792. The first build takes about half a minute, because it compresses
every picture.

Run the tests with:

```bash
uv run pytest site/tests
```

You only need Blender to change the room. [`room/README.md`](room/README.md) explains how.

## Use it for your own resume

Put your facts in `content/resume.yaml`. My name is also on the sign in the room, in the picture
descriptions in `site/page.html` and in the tests, so change those too. The sign needs a new render.

## What's where

| Folder | What's in it |
|---|---|
| `content/` | The facts, and the words of the story |
| `site/` | Page and PDF templates, scroll script, build script and tests |
| `room/` | The Blender scene, and the opening pictures |
| `design/` | The approved sketch, which supplies the other pictures, and earlier ideas |
| `docs/` | Requirements, plan and decisions |

## Credits

The idea of one character moved along by scrolling comes from [david-hckh.com](https://david-hckh.com/).
None of its artwork or code is used.

The page is set in [Jost](https://github.com/indestructible-type/Jost) and
[Figtree](https://github.com/erikdkennedy/figtree).

## License

[MIT](LICENSE). Fonts and bundled libraries keep their own licenses, which sit beside them.
