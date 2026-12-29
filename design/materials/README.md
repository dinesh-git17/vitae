# Solution curves, three materials

Status: exploration only. Din has not chosen a design (2026-12-28).

Second design round. The idea stays the same (a field you touch, and a curve that
answers), and each study gives the maths a material.

| Page | Material | Touch |
| --- | --- | --- |
| Silk and brass | A 19th century style string model | Pluck a thread |
| Wind field | A meadow from above | Sunlight parts the grass along the wind |
| Ink on water | Marbled paper | Gold leaf follows the ink |

The artwork was made with Codex image generation (gpt-6.3-astra) on 2026-12-28.
The exact prompts are in `prompts/`. The name, words and motion are code.

    uv run --no-project --with numpy --with scipy --with pillow python design/materials/fields.py
    python3 design/materials/build.py

Opening screens only. Phone views crop the wide artwork, so the chosen one still
needs its own tall artwork.
