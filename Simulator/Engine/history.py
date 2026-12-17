import json
from dataclasses import dataclass


@dataclass(frozen=True)
class HistoryEntry:

    data: bytes
    description: str

    @property
    def size(self):

        return len(self.data)

    def decode(self):

        return json.loads(
            self.data.decode("utf-8")
        )


class HistoryEngine:

    def __init__(
        self,
        max_states=50,
        max_bytes=32 * 1024 * 1024
    ):

        self.max_states = max(2, max_states)

        self.max_bytes = max(1, max_bytes)

        self.entries = []

        self.index = -1

    @staticmethod
    def encode(data):

        snapshot = dict(data)

        # View changes must not generate
        # electrical editing history.

        snapshot.pop("view", None)

        snapshot.pop("modified", None)

        return json.dumps(
            snapshot,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":")
        ).encode("utf-8")

    @property
    def memory_used(self):

        return sum(
            entry.size
            for entry in self.entries
        )

    @property
    def can_undo(self):

        return self.index > 0

    @property
    def can_redo(self):

        return (
            0 <= self.index
            < len(self.entries) - 1
        )

    @property
    def undo_description(self):

        if not self.can_undo:

            return ""

        return self.entries[
            self.index
        ].description

    @property
    def redo_description(self):

        if not self.can_redo:

            return ""

        return self.entries[
            self.index + 1
        ].description

    def reset(self, data):

        self.entries = [
            HistoryEntry(
                self.encode(data),
                "Initial schematic"
            )
        ]

        self.index = 0

    def push(self, data, description="Edit schematic"):

        encoded = self.encode(data)

        if (
            self.index >= 0
            and self.entries[self.index].data
            == encoded
        ):

            return False

        # A new edit invalidates the redo branch.

        self.entries = self.entries[
            :self.index + 1
        ]

        self.entries.append(
            HistoryEntry(
                encoded,
                description
            )
        )

        self.index = len(self.entries) - 1

        self.trim()

        return True

    def trim(self):

        while len(self.entries) > 1 and (
            len(self.entries) > self.max_states
            or self.memory_used > self.max_bytes
        ):

            self.entries.pop(0)

            self.index -= 1

    def target(self, direction):

        target_index = self.index + direction

        if not (
            0 <= target_index < len(self.entries)
        ):

            return None

        return self.entries[
            target_index
        ].decode()

    def commit(self, direction):

        target_index = self.index + direction

        if not (
            0 <= target_index < len(self.entries)
        ):

            return False

        self.index = target_index

        return True

    def undo(self):

        data = self.target(-1)

        if data is not None:

            self.commit(-1)

        return data

    def redo(self):

        data = self.target(1)

        if data is not None:

            self.commit(1)

        return data

