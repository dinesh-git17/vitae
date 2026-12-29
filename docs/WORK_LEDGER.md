# Work ledger

Newest first. `docs/TASKS.md` has the live status.

## 2026-12-29

- Din tested the live site and accepted Phase 4. All four phases are done.
  - Resume point: nothing is in progress. Ideas for later are in `docs/TASKS.md`.
- Din said go: a public GitHub repo with an MIT licence, and Vercel with dineshd.cv instead of
  Cloudflare hosting. Phase 4 started.
  - `content/resume.yaml` is public now, so its raw notes and open questions moved to `private/`. No
    published fact changed. Two new tests check that the notes stay out and that search engines may
    list the page.
  - The public history starts at one commit, because older ones hold those notes. The full history is
    on the local branch `drafts` on Din's Mac. Never push it.
  - Mail to din@dins.dev arrives.
  - The repo is github.com/dinesh-git17/vitae, and the Vercel project is `vitae` in the team `dins-dev`.
    Pushing does not publish. Build here, then run the deploy command in `AGENTS.md`.
  - Evidence: all 357 deployed files match the build. No console errors, failed requests or sideways
    scrolling in Chrome at desktop and phone sizes. A fresh clone builds and passes its tests.
  - dineshd.cv is live. At Cloudflare it is a CNAME for `@` to `7ea291221c2e7940.vercel-dns-017.com`,
    with the proxy off. The same checks pass there, HTTP redirects to HTTPS, and the PDF, card and
    share tags are right.
  - www.dineshd.cv redirects to dineshd.cv, at Din's request. Vercel does the redirect, and
    Cloudflare has a CNAME for `www` to the same target, with the proxy off.
- Paused before Phase 4 at Din's request. Phases 1 to 3 are accepted, and nothing is live or pushed.
  - Din said to keep everything as is, the GitHub link included. He will fix what needs fixing and
    come back before going live.
  - Resume point: "Build Phase 4". First confirm with Din that the GitHub profile is fixed and that a
    test email to din@dins.dev arrived, then get his go.
- Din tested Phase 3 on his iPhone over Wi-Fi slowed to 10 Mbit, said it was smooth, and accepted it.
  - Unpacking on the phone (Safari 27.2), 40 pictures timed three times each: AVIF took 4 ms, 6 at
    most, and WebP 5 ms, 11 at most. Four at a time, 230 a second against 209.
  - Still open for Phase 4: real mobile data and a real shared link, which need the live address.
  - Resume point: Phase 4, after the checks for Din in `PHASES.md` and his go.
- Phase 3 built: a smaller download, a tab icon and a share preview.
  - The phone downloads 6.87 MB for the whole page, down from 10.84. The target was about 7.
  - The build turns the pictures into AVIF at quality 55 and keeps the results in `site/.cache/`. The
    first build takes about half a minute, later ones a second or two.
  - `room/motion.py` now guesses each point from its neighbours and stores only the miss, in steps of
    1/1600 of the picture width instead of 1/3200. The phone's file went from 2.40 to 1.08 MB. The
    files in `room/frames/` were converted from the old ones, not rendered again, and unpack exactly.
  - Evidence: 30 views compared with the last build, the furthest apart at 42 dB and not visibly
    different. On a simulated 10 Mbit phone connection everything arrives in 5.8 s, was 9.0. Chrome
    holds 60 frames a second. All 23 tests pass, with new ones for the preview and download size.
  - The share preview is a crop of the opening with the sign, robot and window. The tab icon is a
    drawing of the robot's face, and the Home Screen icon is its render.
  - Not tested: unpacking speed on Din's iPhone, and real mobile data, which needs a real address.
    The simulator uses this Mac's chip, so its speed proves nothing about a phone.
- Din said the bars and the contact card are good on his iPhone, and accepted Phase 2. The Wi-Fi
  link is closed.
- Din tried the page on his iPhone and liked it, except the solid tan bars behind Safari's clock and
  toolbar. The room now runs behind both.
  - Cause: Safari never draws sticky things behind its bars. It fills the space with their colour.
  - Fix: the scene stays sticky but has no colour, and two strips behind it carry on the picture.
    Holding the whole scene the way the strips are held also worked, but it hopped about 9 points
    for a frame whenever the toolbar shrank, so only the strips use that.
  - Only on iPhone in Safari 27 and later, the version tested. Older versions and browsers inside
    other apps keep the solid bars.
  - Also fixed: a sideways iPhone got the upright layout, because its usable width is 750.
  - Evidence, iPhone 17 Pro simulator, iOS 27.0: the room fills the screen at every scene, and the
    words stayed still in all 198 frames of a recorded drag. All 20 tests pass, contrast is at least
    4.5 to 1, and Chrome holds 60 frames a second.
  - Known gaps: at the very top of the page the strip behind the clock is one flat wall colour. After
    turning the phone sideways and back, the top bar is flat dark brown until the page reloads.
  - Not tested: Din's iPhone.
- Din said the sign, nav bar and slower scroll feel right, and asked for Phase 2.
- Phase 2 built. `site/build.py` now also writes `Dinesh-Dawonauth-Resume.pdf` and
  `Dinesh-Dawonauth.vcf` into `site/dist/`, from the same facts file. The build stops if the PDF
  runs past one page.
  - Dates sit beside the company, not in a right-hand column. In a column, copied text lost which
    job each date belonged to.
  - The PDF uses fixed-weight fonts from `site/fonts/print.css`. Chrome embedded the page's
    variable fonts as drawings, which some resume readers may not read.
  - Evidence: one tagged Letter page, 39 KB, and its text copies out in reading order. macOS reads
    the card with the right details and no phone number. All 18 tests pass.
  - Not tested: the card on Din's iPhone, or the PDF in a real job application system.
  - Known gap: the PDF fails 3 rules of the strict PDF/UA accessibility standard (link
    descriptions and a metadata block). Phase 2 does not require it.
  - Resume here: Din checks the PDF, and the card on his iPhone, then `Build Phase 3`.
- Din picked the streetcar sign, and asked for a cleaner right edge on it, a nav bar like the
  reference's, and a slower, more guided scroll.
  - Sign: the cream stripe is painted on the casing instead of being a bar that stuck out, and the
    hard-edged window light no longer falls on it. Only pictures 0 to 25 differ from the sketch,
    so only those are in `room/frames/`.
  - Scroll, measured against david-hckh.com with the same wheel input: there one notch glides for
    about 0.65 seconds, and words hold still while one thing moves. Ours moved words with every
    notch, in 0.05 seconds, while the camera moved too. Now words hold still and the room glides.
    The page still scrolls natively, so the "no scroll-jacking" goal in `docs/PRD.md` holds.
  - Evidence: one notch now glides for 0.53 seconds. 60 frames a second on desktop and phone
    sizes in Chrome on this Mac. Text contrast at least 4.5 to 1 at every size measured. 15 tests
    pass. Not tested: Din's iPhone.
  - Resume here: Din checks the page, then `Build Phase 2`.
  - The page no longer matches the sketch in its opening, fonts and scrolling, at Din's request.
    This replaces acceptance check 1 in `docs/PRD.md` for those parts.
- Din approved the plan in `docs/PLAN.md`: page, then PDF and contact card, then smaller
  downloads, then publishing on his word.
- Phase 1 built in `site/`. The story's words moved into `content/resume.yaml`, unchanged.
  - Evidence: screenshots of the built page and the sketch are identical, pixel for pixel, at 13
    scroll positions on 6 screen sizes. Compare touch sizes only after the camera settles, about
    1.6 seconds after a scroll. The 14 tests in `site/tests/` pass.
  - Not tested: the built page on Din's iPhone. It uses the same script and pictures as the
    sketch he tested, plus the ending.
  - Resume here: Din checks the page, then `Build Phase 2`.
- Din scrolled the finished ending and said it feels right.
- Din chose the rendered room and robot in `design/inspection/` as the design to build.
- Decisions before this date are in `design/inspection/README.md` and the Git history.
