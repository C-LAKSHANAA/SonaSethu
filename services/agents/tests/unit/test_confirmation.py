"""Confirmation store: explicit, single-use, sender-bound, expiring."""
from app.intake.confirmation import ConfirmationStore, Resolution


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def make(store, sender="whatsapp:1"):
    return store.create(sender_key=sender, party_id="p1", action="draft_entry", payload={"weight_mg": 95200},
                        readback="95.200 g?", language="en-IN", source_message_id="m1")


def test_button_yes_confirms_once():
    s = ConfirmationStore()
    p = make(s)
    assert s.resolve("whatsapp:1", button_id=p.yes_id)[0] == Resolution.CONFIRMED
    assert s.resolve("whatsapp:1", button_id=p.yes_id)[0] == Resolution.NOT_FOUND     # double tap


def test_text_yes_no_and_unrelated():
    s = ConfirmationStore()
    make(s)
    assert s.resolve("whatsapp:1", text="what is my balance")[0] == Resolution.NOT_A_REPLY
    assert s.resolve("whatsapp:1", text="nahi")[0] == Resolution.REJECTED
    make(s)
    assert s.resolve("whatsapp:1", text="haan")[0] == Resolution.CONFIRMED


def test_other_sender_cannot_confirm():
    s = ConfirmationStore()
    p = make(s, "whatsapp:1")
    assert s.resolve("whatsapp:2", button_id=p.yes_id)[0] == Resolution.NOT_FOUND
    assert s.resolve("whatsapp:2", text="yes")[0] == Resolution.NOT_FOUND


def test_expiry():
    clock = Clock()
    s = ConfirmationStore(ttl_seconds=60, clock=clock)
    p = make(s)
    clock.t = 61
    assert s.resolve("whatsapp:1", button_id=p.yes_id)[0] == Resolution.EXPIRED
    assert s.peek("whatsapp:1") is None


def test_superseded_button_is_ignored():
    s = ConfirmationStore()
    old = make(s)
    new = make(s)
    assert s.resolve("whatsapp:1", button_id=old.yes_id)[0] == Resolution.NOT_FOUND
    assert s.resolve("whatsapp:1", button_id=new.yes_id)[0] == Resolution.CONFIRMED


def test_silence_never_confirms():
    clock = Clock()
    s = ConfirmationStore(ttl_seconds=60, clock=clock)
    make(s)
    clock.t = 10_000
    assert s.peek("whatsapp:1") is None      # nothing happened on its own; it simply expired
