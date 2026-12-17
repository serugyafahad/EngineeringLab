from pathlib import Path
import os

from PySide6.QtCore import QSettings


class ProjectPreferences:

    def __init__(self, settings=None):

        self.settings = (
            settings if settings is not None
            else QSettings(
                "EngineeringLab",
                "CircuitSimulator"
            )
        )

        self.max_recent = 10

    @staticmethod
    def normalize(path):

        return str(
            Path(path).expanduser().resolve()
        )

    def recent_projects(self):

        paths = self.settings.value(
            "projects/recent",
            [],
            type=list
        )

        return [
            str(path)
            for path in paths
        ][:self.max_recent]

    def add_recent(self, path):

        path = self.normalize(path)

        key = os.path.normcase(path)

        paths = [
            old for old in self.recent_projects()
            if os.path.normcase(old) != key
        ]

        paths.insert(0, path)

        self.settings.setValue(
            "projects/recent",
            paths[:self.max_recent]
        )

        self.settings.sync()

    def remove_recent(self, path):

        key = os.path.normcase(
            self.normalize(path)
        )

        paths = [
            old for old in self.recent_projects()
            if os.path.normcase(old) != key
        ]

        self.settings.setValue(
            "projects/recent",
            paths
        )

        self.settings.sync()

    def clear_recent(self):

        self.settings.remove(
            "projects/recent"
        )

        self.settings.sync()

    def autosave_enabled(self):

        return self.settings.value(
            "recovery/enabled",
            True,
            type=bool
        )

    def set_autosave(self, enabled):

        self.settings.setValue(
            "recovery/enabled",
            bool(enabled)
        )

        self.settings.sync()

    def export_scale(self):

        return self.settings.value(
            "export/scale", 3, type=int
        )

    def set_export_scale(self, scale):

        self.settings.setValue(
            "export/scale", int(scale)
        )

        self.settings.sync()

    def export_theme(self):

        return self.settings.value(
            "export/theme",
            "Current",
            type=str
        )

    def set_export_theme(self, theme):

        self.settings.setValue(
            "export/theme", theme
        )

        self.settings.sync()

