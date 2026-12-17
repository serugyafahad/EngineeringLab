from itertools import count

from PySide6.QtCore import QPointF

from Simulator.components import (
    ComponentItem,
    LIBRARY
)

from Simulator.wiring import Terminal

from Simulator.junctions import JunctionItem

from Simulator.branch_wiring import (
    BranchWireItem
)

from Simulator.Engine.project import (
    validate_project,
    ProjectError,
    FORMAT,
    VERSION
)


def point_data(point):

    return [
        round(point.x(), 8),
        round(point.y(), 8)
    ]


def serialize_endpoint(endpoint):

    if isinstance(endpoint, Terminal):

        return {
            "type": "component",
            "name": endpoint.component.name,
            "pin": endpoint.index
        }

    if isinstance(endpoint, JunctionItem):

        return {
            "type": "junction",
            "id": endpoint.name
        }

    raise ProjectError(
        "Unsupported electrical endpoint."
    )


def serialize_canvas(canvas):

    components = []

    for item in sorted(
        canvas.components(),
        key=lambda c: c.name
    ):

        components.append({
            "name": item.name,
            "kind": item.kind,
            "value": str(item.value),
            "position": point_data(item.pos()),
            "rotation": int(item.rotation()) % 360,
            "label_offset": getattr(
                item,
                "label_offset",
                None
            )
        })

    junctions = [
        {
            "id": item.name,
            "position": point_data(item.position())
        }
        for item in sorted(
            canvas.junctions,
            key=lambda j: j.name
        )
    ]

    wires = []

    for wire in canvas.wires:

        wires.append({
            "start": serialize_endpoint(
                wire.start
            ),

            "end": serialize_endpoint(
                wire.end
            ),

            "waypoints": [
                point_data(point)
                for point in getattr(
                    wire, "waypoints", []
                )
            ],

            "points": [
                point_data(point)
                for point in wire.points
            ],

            "vertical": bool(
                getattr(wire, "vertical", False)
            ),

            "route_valid": bool(
                getattr(
                    wire, "route_valid", True
                )
            )
        })

    return {
        "format": FORMAT,

        "version": VERSION,

        "components": components,

        "junctions": junctions,

        "wires": wires,

        "view": {
            "zoom": canvas.transform().m11(),

            "center": point_data(
                canvas.mapToScene(
                    canvas.viewport()
                    .rect().center()
                )
            ),

            "grid": canvas.scene().grid_visible,

            "show_nodes": canvas.show_nodes
        }
    }


def prepare_project(canvas, data):

    validate_project(data)

    components = {}

    junctions = {}

    wires = []

    for record in data["components"]:

        kind = record["kind"]

        if kind not in LIBRARY:

            raise ProjectError(
                f"Unsupported component: {kind}"
            )

        item = ComponentItem(
            kind,
            record["name"],
            record["value"]
        )

        item.setPos(
            QPointF(*record["position"])
        )

        item.setRotation(
            record["rotation"]
        )

        components[item.name] = item

    for record in data["junctions"]:

        item = JunctionItem(
            QPointF(*record["position"])
        )

        item.name = record["id"]

        item.setToolTip(item.name)

        junctions[item.name] = item

    def resolve(endpoint):

        if endpoint["type"] == "component":

            component = components[
                endpoint["name"]
            ]

            index = endpoint["pin"]

            if index >= len(component.pins()):

                raise ProjectError(
                    "Invalid component terminal."
                )

            return Terminal(
                component, index
            )

        return junctions[endpoint["id"]]

    provider = (
        lambda: list(components.values())
    )

    for record in data["wires"]:

        start = resolve(record["start"])
        end = resolve(record["end"])

        points = [
            QPointF(*point)
            for point in record["points"]
        ]

        def matches(a, b):

            return (
                (a - b).manhattanLength()
                < 0.0001
            )

        if not matches(
            points[0], start.position()
        ):

            raise ProjectError(
                "Wire start does not match its terminal."
            )

        if not matches(
            points[-1], end.position()
        ):

            raise ProjectError(
                "Wire end does not match its terminal."
            )

        wire = BranchWireItem(
            start,
            end,
            provider,

            [
                QPointF(*point)
                for point
                in record.get("waypoints", [])
            ],

            record.get("vertical", False),

            initial_points=points
        )

        wire.route_valid = record.get(
            "route_valid", True
        )

        wires.append(wire)

    return (
        list(components.values()),
        list(junctions.values()),
        wires
    )


def restore_canvas(canvas, data):

    components, junctions, wires = (
        prepare_project(canvas, data)
    )

    canvas.cancel()

    canvas.clear_wiring()

    canvas.scene().clearSelection()

    for item in canvas.components():

        canvas.scene().removeItem(item)

    for item in components:

        canvas.scene().addItem(item)

    for junction in junctions:

        canvas.register_junction(junction)

    for wire in wires:

        wire.component_provider = (
            canvas.components
        )

        canvas.register_wire(wire)

    # Prevent duplicate junction IDs after loading.

    import Simulator.junctions as module

    highest = max(
        [
            int(j.name[1:])
            for j in junctions
            if j.name.startswith("J")
            and j.name[1:].isdigit()
        ],
        default=0
    )

    module.junction_ids = count(
        highest + 1
    )

    view = data.get("view", {})

    canvas.resetTransform()

    zoom = float(view.get("zoom", 1.0))

    canvas.scale(zoom, zoom)

    canvas.centerOn(
        QPointF(
            *view.get("center", [0, 0])
        )
    )

    canvas.scene().grid_visible = bool(
        view.get("grid", True)
    )

    canvas.show_nodes = bool(
        view.get("show_nodes", False)
    )

    canvas.refresh_node_labels()

    canvas.scene().invalidate()

    canvas.viewport().update()

    canvas.message.emit(
        "Schematic project restored successfully."
    )



# STAGE04_4_PROJECT_METADATA

from copy import deepcopy


_original_serialize_canvas = serialize_canvas

_original_restore_canvas = restore_canvas


def serialize_canvas(canvas):

    data = _original_serialize_canvas(canvas)

    metadata = getattr(
        canvas, "project_metadata", {}
    )

    if metadata:

        data["metadata"] = deepcopy(metadata)

    return data


def restore_canvas(canvas, data):

    metadata = data.get("metadata", {})

    if not isinstance(metadata, dict):

        raise ProjectError(
            "Invalid project metadata."
        )

    _original_restore_canvas(canvas, data)

    canvas.project_metadata = deepcopy(metadata)

