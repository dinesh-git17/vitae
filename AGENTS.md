# dineshd.cv

Din's resume site. Start with `docs/PHASES.md` and `docs/TASKS.md`.

## Commands

    uv run site/build.py                 # build page, PDF and card into site/dist/ (needs Chrome)
    uv run pytest site/tests             # check the built page (needs Chrome)
    python3 -m http.server 8792 --bind 127.0.0.1 --directory site/dist
    vercel deploy site/dist --project vitae --scope dins-dev --prod    # publish the built page

## Rules

- `content/resume.yaml` is the only place for facts. Read the rules at its top before editing.
- Never put anything from `private/` in the page, docs, commits or output.
- Leave `design/inspection/` as it is. It is the approved sketch, and the build uses its pictures.
- Change the room in `room/` instead. The build lays its pictures over the sketch's. See `room/README.md`.
- Nothing goes live and nothing is pushed until Din says so.
- The repo is public. Never push the local branch `drafts`, which holds the history from before that.
