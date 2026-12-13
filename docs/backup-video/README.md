# Backup demo video (owner: D; plan Task 7)

`sonasetu-demo-backup.mp4`: 2 min 3 s, 1920×1080, 30 fps, silent with captions, 3 MB. It follows
`docs/demo-script.md` beat by beat, so the presenter can jump to any moment if the live demo fails.

**Everything on screen is the real SonaSetu web app.** It was filmed on its built-in demo data (C's fixtures,
the `-Fixtures` mode), with the jeweller's and the karigar's phones side by side. The statement page is D's
real PDF renderer with the golden J-1042 numbers. The one thing not in the recording is the WhatsApp voice
flow (B's agents); a caption card says so, and it is shown live.

| Time | Scene |
|---|---|
| 0:00 | Title, the problem |
| 0:12 | Moment 1, Do-Kaanta: both weigh, 0.040 g mismatch, re-weigh, locked |
| 0:35 | Moment 2, Paani Pariksha: purity drop, then brass |
| 0:50 | J-1042: fine gold, loss, Borderline, ₹39,196.25, both sign, statement PDF |
| 1:24 | Moment 3, the karigar's view in Kannada; the jeweller's coarse view; Sona Patra |
| 1:50 | Voice note (shown live), close |

## Re-record it after the app changes (about 3 minutes)

From the repo root, with C's app built in fixtures mode and running (`.\infra\up.ps1 -Fixtures`, or
`npm run build && npx next start` in `apps/web` with `NEXT_PUBLIC_API_BASE` empty). Needs Node, Python with
Pillow and WeasyPrint, `pdftoppm` (poppler) and `ffmpeg`:

```bash
export VIDEO_WORK=/tmp/sonasetu-video        # scratch folder for stills and clips
cp docs/backup-video/capture.mjs tests/e2e/web/ && (cd tests/e2e/web && WEB=http://localhost:3000 node capture.mjs); rm tests/e2e/web/capture.mjs
python docs/backup-video/render_documents.py # statement and challan pages
python docs/backup-video/compose.py          # one 1920x1080 frame per scene
sh docs/backup-video/encode.sh               # clips, then the MP4 here
```

- `capture.mjs` runs from `tests/e2e/web` because it uses that folder's Playwright.
- If a screen's wording changes, update its selector in `capture.mjs` and its caption in `compose.py`
  (`SCENES`).
- Look at the frames before encoding.
