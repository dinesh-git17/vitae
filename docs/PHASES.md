# Build guide

Say "Build Phase N" in a fresh chat. Each phase stops for Din to check. Live status is in
[TASKS.md](TASKS.md), and dated decisions are in [WORK_LEDGER.md](WORK_LEDGER.md).

| Command | Assignment | Deliverable | Needs |
|---|---|---|---|
| [Build Phase 1](#phase-1-the-page) | The page | `site/`, building the approved design | The approved sketch |
| [Build Phase 2](#phase-2-pdf-and-contact-card) | PDF and contact card | Both files, linked from the page | Phase 1 |
| [Build Phase 3](#phase-3-ready-for-visitors) | Ready for visitors | Smaller download, tab icon, share preview | Phase 2 |
| [Build Phase 4](#phase-4-publish) | Publish | dineshd.cv is live | Phase 3, and Din's go |

Read first: [PRD.md](PRD.md), [PLAN.md](PLAN.md), `content/resume.yaml` and
`design/inspection/README.md`. Commands are in [AGENTS.md](../AGENTS.md).

## Phase 1: the page

- Fill the approved design from `content/resume.yaml`.
- Keep the sketch's look, words and scrolling.

Finish when:

- Screenshots match the sketch at desktop, short laptop, tablet, phone, small phone and
  sideways phone sizes.
- Changing a fact in a copy of the file changes the page.
- No raw source text or private notes are in the output.
- Keyboard, reduced motion and no JavaScript work. No overflow or console errors.

Review: the built page on this Mac.

## Phase 2: PDF and contact card

- Make a one-page PDF with a plain layout for printing and for job application systems.
- Make the contact card: name, job title, email, website and LinkedIn. No phone number.
- Link both from the page.

Finish when:

- The PDF is one Letter page, tagged, and its text copies out in reading order.
- The card opens on Din's iPhone with the right details.
- Phase 1 checks still pass.

Review: the PDF, and the card on Din's iPhone.

## Phase 3: ready for visitors

- Shrink the pictures and movement data. Test unpacking speed on Din's iPhone.
- Add a tab icon, a share preview image and the matching page details.

Finish when:

- The phone download is under about 7 MB.
- Din's iPhone stays smooth on mobile data.
- The preview image and text are right in the page source.

Review: the page on Din's iPhone, and the preview image.

## Phase 4: publish

Before starting, Din:

- fixes the GitHub bio, banner and dead links, or leaves GitHub off the page for launch
- confirms a test email to din@dins.dev arrives
- says go

Then remove `noindex`, publish to Vercel and connect dineshd.cv.

Finish when the live site passes the same checks, and the PDF, card and share preview work from
the real address.
