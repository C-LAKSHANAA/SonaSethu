"""Identity resolution: channel sender -> SonaSetu party.

The sender id comes from the channel (WhatsApp ``from`` in a signature-checked
payload, Telegram chat id), never from message text, so nobody can claim to be
someone else by typing a phone number.

The contract has no phone->party lookup yet (proposal P-6). Until then the
directory is a JSON file (IDENTITY_FILE, default: the fictional demo parties).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_FILE = Path(__file__).with_name("demo_parties.json")


@dataclass(frozen=True)
class Party:
    party_id: str
    role: str
    name: str
    language: str = "en-IN"
    karigar_id: str | None = None      # for a karigar_helper: whose helper


class IdentityDirectory:
    def __init__(self, parties: list[Party], channel_ids: dict[str, str]) -> None:
        self._by_id = {p.party_id: p for p in parties}
        self._by_channel = dict(channel_ids)          # "<channel>:<sender_id>" -> party_id

    @classmethod
    def from_file(cls, path: str | Path | None = None) -> "IdentityDirectory":
        data = json.loads(Path(path or DEFAULT_FILE).read_text(encoding="utf-8"))
        parties = [Party(**p) for p in data["parties"]]
        return cls(parties, data.get("channel_ids", {}))

    def resolve(self, channel: str, sender_id: str) -> Party | None:
        party_id = self._by_channel.get(f"{channel}:{sender_id}")
        if party_id is None and channel == "simulator":
            # The simulator uses the same phone numbers as WhatsApp.
            party_id = self._by_channel.get(f"whatsapp:{sender_id}")
        return self._by_id.get(party_id) if party_id else None

    def all_parties(self) -> list[Party]:
        return list(self._by_id.values())

    def get(self, party_id: str) -> Party | None:
        return self._by_id.get(party_id)

    def name_of(self, party_id: str) -> str | None:
        p = self._by_id.get(party_id)
        return p.name if p else None

    def contact_of(self, party_id: str, channel: str = "whatsapp") -> str | None:
        for key, pid in self._by_channel.items():
            if pid == party_id and key.startswith(f"{channel}:"):
                return key.split(":", 1)[1]
        return None
