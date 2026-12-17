import json
import os
import math

from pathlib import Path
from tempfile import NamedTemporaryFile
from datetime import datetime


FORMAT = "EngineeringLab"
VERSION = 1


class ProjectError(Exception):
    pass


def validate_project(data):

    if not isinstance(data, dict):
        raise ProjectError("Invalid project structure.")

    if data.get("format") != FORMAT:
        raise ProjectError("Not an EngineeringLab project.")

    if data.get("version") != VERSION:
        raise ProjectError("Unsupported project version.")

    for key in ("components", "junctions", "wires"):

        if not isinstance(data.get(key), list):

            raise ProjectError(
                f"Invalid project section: {key}"
            )

    def check_point(point):

        if (
            not isinstance(point, list)
            or len(point) != 2
            or not all(
                isinstance(x, (int, float))
                and math.isfinite(x)
                and abs(x) <= 1000000
                for x in point
            )
        ):

            raise ProjectError(
                "Invalid schematic coordinates."
            )

    components = {}
    junctions = set()

    for item in data["components"]:

        name = item["name"]

        if not isinstance(name, str) or not name:

            raise ProjectError(
                "Invalid component name."
            )

        if name.upper() in components:

            raise ProjectError(
                f"Duplicate component: {name}"
            )

        components[name.upper()] = item

        check_point(item["position"])

        if item["rotation"] not in (
            -270, -180, -90, 0, 90, 180, 270
        ):

            raise ProjectError(
                f"Invalid rotation: {name}"
            )

        if not isinstance(item["value"], str):

            raise ProjectError(
                f"Invalid component value: {name}"
            )

    for item in data["junctions"]:

        name = item["id"]

        if not isinstance(name, str) or not name:

            raise ProjectError(
                "Invalid junction identity."
            )

        if name in junctions:

            raise ProjectError(
                f"Duplicate junction: {name}"
            )

        junctions.add(name)

        check_point(item["position"])

    def check_endpoint(endpoint):

        kind = endpoint["type"]

        if kind == "component":

            name = endpoint["name"].upper()

            if name not in components:

                raise ProjectError(
                    f"Missing component: {name}"
                )

            index = endpoint["pin"]

            count = (
                1
                if components[name]["kind"] == "GND"
                else 2
            )

            if (
                type(index) is not int
                or not 0 <= index < count
            ):

                raise ProjectError(
                    f"Invalid terminal: {name}"
                )

        elif kind == "junction":

            if endpoint["id"] not in junctions:

                raise ProjectError(
                    "Missing electrical junction."
                )

        else:

            raise ProjectError(
                "Unsupported endpoint type."
            )

    for wire in data["wires"]:

        check_endpoint(wire["start"])
        check_endpoint(wire["end"])

        if wire["start"] == wire["end"]:

            raise ProjectError(
                "Wire connects an endpoint to itself."
            )

        for point in wire.get("waypoints", []):

            check_point(point)

        points = wire.get("points", [])

        if len(points) < 2:

            raise ProjectError(
                "Wire has no valid geometry."
            )

        for point in points:

            check_point(point)

        for a, b in zip(points, points[1:]):

            if a[0] != b[0] and a[1] != b[1]:

                raise ProjectError(
                    "Nonorthogonal wire detected."
                )

    view = data.get("view", {})

    if not isinstance(view, dict):

        raise ProjectError("Invalid view settings.")

    check_point(
        view.get("center", [0, 0])
    )

    zoom = view.get("zoom", 1.0)

    if (
        not isinstance(zoom, (int, float))
        or not math.isfinite(zoom)
        or not 0.01 <= zoom <= 100
    ):

        raise ProjectError(
            "Invalid canvas zoom."
        )

    return data


def save_project(path, data):

    path = Path(path)

    data = dict(data)

    data["format"] = FORMAT

    data["version"] = VERSION

    data["modified"] = (
        datetime.now().isoformat(
            timespec="seconds"
        )
    )

    validate_project(data)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = None

    try:

        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            suffix=".tmp",
            delete=False
        ) as file:

            temporary = Path(file.name)

            json.dump(
                data,
                file,
                indent=2,
                ensure_ascii=False,
                allow_nan=False
            )

            file.flush()

            os.fsync(file.fileno())

        os.replace(temporary, path)

    finally:

        if temporary is not None:

            temporary.unlink(
                missing_ok=True
            )

    return path


def load_project(path):

    path = Path(path)

    if path.stat().st_size > 25 * 1024 * 1024:

        raise ProjectError(
            "Project exceeds the 25 MB size limit."
        )

    try:

        data = json.loads(
            path.read_text(
                encoding="utf-8-sig"
            )
        )

        return validate_project(data)

    except (
        KeyError,
        TypeError,
        ValueError
    ) as error:

        raise ProjectError(
            f"Malformed project: {error}"
        ) from error

