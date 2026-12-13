"""WhatsApp simulator for the SonaSetu agents service.

Sends fake inbound messages as a given phone number and prints the normalized
event and the bot's replies. No Meta account needed. Everything it shows is
labelled SIMULATOR: nothing is sent to real WhatsApp.

One-shot (needs the service running: uvicorn app.main:app --port 8100):
  python scripts/simulate.py --from 919100000101 --text "J-1042 95.200 gram 22 carat"
  python scripts/simulate.py --from 919100000101 --button "confirm:<token>:yes"
  python scripts/simulate.py --from 919100000101 --audio note.ogg --transcript "J-1043 casting ho gaya"
  python scripts/simulate.py --from 919100000101 --image scale.jpg
  python scripts/simulate.py --from 919100000101 --text "hi" --message-id m1   (run twice: 2nd is a duplicate)

Interactive (keeps the conversation; --inprocess needs no running server):
  python scripts/simulate.py --interactive --inprocess --from 919100000101
  commands: /yes  /no  (press the last buttons)   /repeat  (resend last message id)
            /audio <file> | <transcript>   /image <file>   /as <phone>   /muhurat   /quit
Demo parties: 919100000101 Manjunath (karigar), 919100000102 Rakesh (karigar),
              919100000201 Suresh (helper), 919100000001 Ravi Jewellers (jeweller).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import uuid
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVICE_DIR))
sys.path.insert(0, str(SERVICE_DIR.parent.parent / "packages" / "prompts"))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")     # Hindi/Kannada on the Windows console


class HttpTarget:
    def __init__(self, url: str) -> None:
        import httpx
        self._client = httpx.Client(base_url=url, timeout=60)

    def post(self, path: str, body: dict | None = None) -> dict:
        r = self._client.post(path, json=body)
        if r.status_code >= 400:
            raise SystemExit(f"HTTP {r.status_code}: {r.text[:300]}")
        return r.json()


class InProcessTarget:
    def __init__(self) -> None:
        import logging
        logging.disable(logging.INFO)
        from fastapi.testclient import TestClient
        from app.main import app
        self._cm = TestClient(app)
        self._client = self._cm.__enter__()

    def post(self, path: str, body: dict | None = None) -> dict:
        r = self._client.post(path, json=body)
        if r.status_code >= 400:
            raise SystemExit(f"HTTP {r.status_code}: {r.text[:300]}")
        return r.json()


def b64file(path: str) -> str:
    data = Path(path).read_bytes()
    if len(data) > 10 * 1024 * 1024:
        raise SystemExit("file too large for the simulator (10 MB max)")
    return base64.b64encode(data).decode()


def show(result: dict, verbose: bool) -> list[str]:
    ev = result["normalized_event"]
    print(f"\n[SIMULATOR] in  <- {ev['sender_id']} {ev['message_type']} id={ev['message_id']}")
    if verbose:
        print("  normalized event:", json.dumps(ev, ensure_ascii=False))
    if result.get("transcript"):
        print(f"  transcript: {result['transcript']}")
    if result.get("intake") and verbose:
        print("  intake:", json.dumps(result["intake"], ensure_ascii=False))
    if result["duplicate"]:
        print("  DUPLICATE message id: ignored, nothing processed")
        return []
    print(f"  status={result['status']} agent={result['agent']}")
    buttons: list[str] = []
    for rep in result["replies"]:
        print(f"[SIMULATOR] out -> ({rep['kind']})")
        for line in (rep.get("text") or "").splitlines():
            print(f"    {line}")
        for b in rep.get("buttons") or []:
            print(f"    [ {b['title']} ]  id={b['id']}")
            buttons.append(b["id"])
    if verbose and result.get("audit"):
        a = result["audit"]
        print(f"  audit: agent={a['agent_name']} tools={a['tools_called']} status={a['status']} "
              f"persisted={a['persisted']}")
    return buttons


def build_body(sender: str, *, text=None, audio=None, transcript=None, image=None, button=None,
               message_id=None, language=None) -> dict:
    body: dict = {"sender": sender, "message_id": message_id or f"sim-{uuid.uuid4()}"}
    if language:
        body["language"] = language
    if button:
        body["button_id"] = button
    elif audio:
        body.update(audio_base64=b64file(audio), transcript=transcript,
                    audio_mime="audio/ogg" if audio.endswith((".ogg", ".opus")) else "audio/mpeg")
    elif image:
        body.update(image_base64=b64file(image), text=text)
    else:
        body["text"] = text or ""
    return body


def interactive(target, sender: str, verbose: bool) -> None:
    print("SonaSetu WhatsApp SIMULATOR. Type a message, or /help.")
    last_buttons: list[str] = []
    last_body: dict | None = None
    while True:
        try:
            line = input(f"{sender}> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not line:
            continue
        body = None
        if line in ("/quit", "/exit"):
            return
        if line == "/help":
            print(__doc__)
            continue
        if line.startswith("/as "):
            sender = line[4:].strip()
            continue
        if line == "/muhurat":
            print(json.dumps(target.post("/internal/muhurat/run"), ensure_ascii=False, indent=2))
            continue
        if line in ("/yes", "/no"):
            ids = [b for b in last_buttons if b.endswith(line[1:])]
            if not ids:
                print("  (no buttons to press)")
                continue
            body = build_body(sender, button=ids[0])
        elif line == "/repeat":
            if not last_body:
                continue
            body = last_body
        elif line.startswith("/audio "):
            path, _, transcript = line[7:].partition("|")
            body = build_body(sender, audio=path.strip(), transcript=transcript.strip() or None)
        elif line.startswith("/image "):
            body = build_body(sender, image=line[7:].strip())
        else:
            body = build_body(sender, text=line)
        last_body = body
        buttons = show(target.post("/simulator/messages", body), verbose)
        if buttons:
            last_buttons = buttons


def main() -> None:
    ap = argparse.ArgumentParser(description="SonaSetu WhatsApp simulator")
    ap.add_argument("--from", dest="sender", default="919100000101", help="sender phone number")
    ap.add_argument("--text")
    ap.add_argument("--audio", help="audio file to send as a voice note")
    ap.add_argument("--transcript", help="what the voice note says (used by mock speech)")
    ap.add_argument("--image", help="image file to send")
    ap.add_argument("--button", help="button id to press")
    ap.add_argument("--message-id", help="fixed message id (resend to test idempotency)")
    ap.add_argument("--lang", choices=["en-IN", "hi-IN", "kn-IN"])
    ap.add_argument("--url", default=os.environ.get("AGENTS_URL", "http://localhost:8100"))
    ap.add_argument("--inprocess", action="store_true", help="run the service inside this process")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    target = InProcessTarget() if args.inprocess else HttpTarget(args.url)
    if args.interactive:
        interactive(target, args.sender, args.verbose)
        return
    if not any([args.text, args.audio, args.image, args.button]):
        ap.error("give --text, --audio, --image or --button (or use --interactive)")
    body = build_body(args.sender, text=args.text, audio=args.audio, transcript=args.transcript, image=args.image,
                      button=args.button, message_id=args.message_id, language=args.lang)
    show(target.post("/simulator/messages", body), verbose=True)


if __name__ == "__main__":
    main()
