from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from .project import save_project, load_project


class RecoveryEngine:

    def __init__(self, directory, max_versions=5):

        self.directory = Path(directory)

        self.directory.mkdir(
            parents=True,
            exist_ok=True
        )

        self.max_versions = max(
            1, int(max_versions)
        )

    def snapshots(self):

        return sorted(
            self.directory.glob("Recovery_*.elab"),
            key=lambda path: path.name,
            reverse=True
        )

    def write(self, data, original_path=None):

        snapshot = dict(data)

        now = datetime.now(timezone.utc)

        snapshot["recovery"] = {
            "timestamp": now.isoformat(),

            "original_path": (
                str(original_path)
                if original_path is not None
                else None
            )
        }

        stamp = now.strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        filename = (
            f"Recovery_{stamp}_"
            f"{uuid4().hex[:8]}.elab"
        )

        path = self.directory / filename

        save_project(path, snapshot)

        self.prune()

        return path

    def prune(self):

        for path in self.snapshots()[
            self.max_versions:
        ]:

            path.unlink(missing_ok=True)

    def available(self):

        results = []

        for path in self.snapshots():

            try:

                data = load_project(path)

            except Exception:

                # Retain damaged files for manual recovery.
                continue

            results.append((path, data))

        return results

    def latest(self):

        results = self.available()

        return results[0] if results else None

    def clear(self):

        for path in self.snapshots():

            path.unlink(missing_ok=True)

