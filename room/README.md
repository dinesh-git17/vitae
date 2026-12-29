# The room

The sketch's room with Din's name on a streetcar sign. `scene.py` started as a copy of
`design/inspection/scene.py` and uses that folder's textures.

`frames/` holds only the pictures that differ from the sketch: 0 to 25, where the sign is in view.
`site/build.py` lays them over the sketch's. `motion.bin` covers the whole move.
`motion.py` explains how it is packed, and `site/scene.js` unpacks it. The sketch's own copies are
in an older layout that only the sketch can read.

    PICTURES=$(seq -s, 0 25 | sed 's/,$//') zsh ./render.sh wide tall

`--bare` leaves the sign out, to compare. The lettering is Jost, licence in `OFL.txt`.
