# The inspection

Status: the approved design (Din, 2026-12-29). The real page is built from it in `site/`, which
uses the pictures in `frames/`. Change the page there, not here.

Inspired by how [david-hckh.com](https://david-hckh.com/) tells its story: one character,
moved along by scrolling. None of its artwork, code, colours or characters are used.

**The idea.** The room introduces Din before the robot appears, because a stranger could not
follow the first sketch (Din, 2026-12-29). The camera slows down at each stop:

1. The bookshelf: math at Carleton.
2. The monitor: data work at Meridian.
3. The robot: testing AI agents. It says it is done.
4. The scan: a ring of light turns its body clear. A part is missing, so its sign changes
   from DONE to CHECKING to NOT DONE.

Then the repair, and the sign says DONE again.

Then the work history, education and skills, on a sheet of paper.

The facts and the story's words now live in `content/resume.yaml`.

**The ending.** The robot finds the missing part, fits it, gets checked again and passes.
Din approved the stills and confirmed the words are true of his work (2026-12-29). `ending()`
in `scene.py` starts where the scan stops, so the scenes before it did not change. The four
stills he approved are kept in `ending/`. The final version differs a little: the cat's face
shows on phones, and the robot watches the ring.

**The scrolling.** Din asked for a natural scroll with no scroll-jacking (2026-12-29).

- The page scrolls normally. The words are part of it and move with it. Only the picture
  behind stays put.
- The camera always moves while you scroll. It follows one smooth curve, `glide` in
  `scene.py`, and slows near each stop.
- Touch screens get 40% more scroll per scene (`--pace`). On Din's iPhone one swipe covered
  1.3 screens, which was a whole scene, and he found it too fast (2026-12-29).
- There are 167 pictures. From the repair on (`FINE`) there are two per step, because the ring
  and the hands move faster there and looked torn if you stopped between pictures. `motion.bin` says how every point travels between each pair, so
  `scene.js` can draw any view in between. Without that, the fastest part of the move jumped
  about 100 pixels at a time.
- With reduced motion, no JavaScript or no WebGL 2, the page shows still pictures.

- The room follows a picture Din gave of his real setup: walnut desk, shelf, otters, black
  cat, dome lamp, and Toronto in the snow.
- The robot's colours, split windscreen and sign come from Toronto's old red and cream
  streetcars.
- All models are made in code in `scene.py`. Nothing is downloaded.

## Open it

    python3 -m http.server 8791 --bind 127.0.0.1 --directory design/inspection

Then open http://127.0.0.1:8791/ and scroll.

## Rebuild it

    uv run --no-project --with pillow python design/inspection/textures.py
    zsh design/inspection/render.sh

Add `wide` or `tall` to render one set only. Set `PICTURES=96,97` to redraw only those. If you move the stops in `scene.py`, change the
`data-picture` numbers and the still pictures in `index.html` to match.

The sketch plays rendered pictures. A finished version could run the same models live in the
browser instead. That choice is open.

The font is Familjen Grotesk. Its licence is in `fonts/`.
