# What dineshd.cv has to do

Approved by Din on 2026-12-29. Requirements change only when Din says so.

## Goal

A stranger should learn who Din is, what he does and how to reach him, and want to keep
scrolling. A recruiter should be able to take a normal resume away.

## In scope

- One page: the room and robot story, then work history, education, skills and links.
- A one-page PDF resume with a plain layout.
- A contact card that saves Din to a phone's contacts.
- All three made from `content/resume.yaml`.

## Not in scope for launch

- Projects, and a link to dins.dev. Both wait for Din.
- Live 3D, a blog, a contact form, analytics, accounts.

## Rules

- Only facts Din confirmed. The rules at the top of `content/resume.yaml` apply to all three.
- The page scrolls normally. No scroll-jacking.
- It works with reduced motion, without JavaScript and by keyboard.
- Nothing goes live until Din says so.

## Acceptance

1. The page matches the approved sketch in `design/inspection/` at every tested size.
2. Changing a fact in `content/resume.yaml` changes it everywhere it appears.
3. The PDF is one page, and its text copies out in reading order.
4. The contact card opens on Din's iPhone with the right details.
5. The phone download is under about 7 MB, and Din's iPhone stays smooth on mobile data.
6. Text contrast is at least 4.5 to 1, or 3 to 1 for large text. No sideways scrolling and no
   console errors.
