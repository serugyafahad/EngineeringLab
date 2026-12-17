from PySide6.QtCore import QPointF, Qt

from PySide6.QtGui import QColor, QPen

from Simulator.wiring import (
    Terminal,
    RoutedWireItem,
    routed_points,
    wire_path
)

from Simulator.router import (
    astar,
    component_obstacles,
    terminal_exit,
    segment_clear,
    simplify_points
)


def branch_route(
    start,
    end,
    components,
    waypoints=(),
    vertical=False
):

    obstacles = component_obstacles(
        components
    )

    a = start.position()

    b = end.position()

    if a == b:

        return None

    # Direct connections to nearby junctions are
    # allowed along the outward terminal direction.

    if not waypoints and (
        a.x() == b.x() or
        a.y() == b.y()
    ):

        direct = True

        for endpoint, other in (
            (start, b),
            (end, a)
        ):

            if isinstance(endpoint, Terminal):

                pin = endpoint.position()

                direction = (
                    terminal_exit(endpoint) - pin
                )

                delta = other - pin

                dot = (
                    direction.x() * delta.x() +
                    direction.y() * delta.y()
                )

                cross = (
                    direction.x() * delta.y() -
                    direction.y() * delta.x()
                )

                if dot <= 0 or abs(cross) > 0.01:

                    direct = False

        ignored = [
            endpoint.component
            for endpoint in (start, end)
            if isinstance(endpoint, Terminal)
        ]

        remaining = [
            item for item in obstacles
            if item[0] not in ignored
        ]

        if direct and segment_clear(
            a, b, remaining
        ):

            return [a, b]

    def access_point(endpoint):

        pin = endpoint.position()

        if isinstance(endpoint, Terminal):

            exit_point = terminal_exit(
                endpoint
            )

            if not segment_clear(
                pin,
                exit_point,
                obstacles,
                ignore=endpoint.component
            ):

                return None

            return exit_point

        return pin

    first = access_point(start)

    last = access_point(end)

    if first is None or last is None:

        return None

    anchors = [first]

    for point in waypoints:

        if point not in (
            a, b, first, last
        ):

            anchors.append(QPointF(point))

    anchors.append(last)

    points = [a, first]

    for p, q in zip(anchors, anchors[1:]):

        if p == q:

            continue

        route = astar(
            p, q, obstacles, vertical
        )

        if route is None:

            return None

        # Reject rounding errors instead of creating
        # disconnected or diagonal segments.

        if route[0] != p or route[-1] != q:

            return None

        points.extend(route)

    points.append(last)

    points.append(b)

    return simplify_points(points)


class BranchWireItem(RoutedWireItem):

    def __init__(
        self,
        start,
        end,
        component_provider,
        waypoints=(),
        vertical=False,
        initial_points=None
    ):

        self.component_provider = (
            component_provider
        )

        self.route_valid = True

        self.routing_signature = None

        self.initial_points = initial_points

        super().__init__(
            start,
            end,
            waypoints,
            vertical
        )

    def refresh(self):

        components = self.component_provider()

        signature = (
            tuple(sorted(
                (
                    id(c),
                    c.pos().x(),
                    c.pos().y(),
                    c.rotation()
                )
                for c in components
            )),
            self.start.position().x(),
            self.start.position().y(),
            self.end.position().x(),
            self.end.position().y(),
            tuple(
                (p.x(), p.y())
                for p in self.waypoints
            ),
            self.vertical
        )

        if signature == self.routing_signature:

            return

        self.routing_signature = signature

        if self.initial_points is not None:

            route = self.initial_points

            self.initial_points = None

        else:

            route = branch_route(
                self.start,
                self.end,
                components,
                self.waypoints,
                self.vertical
            )

        self.route_valid = route is not None

        if route is None:

            route = routed_points(
                self.start.position(),
                self.end.position(),
                self.waypoints,
                self.vertical
            )

        self.points = route

        self.setPath(
            wire_path(self.points)
        )

        self.update()

    def paint(self, painter, option, widget=None):

        color = "#22c55e"

        if not self.route_valid:

            color = "#ef4444"

        elif self.isSelected():

            color = "#f59e0b"

        pen = QPen(QColor(color), 2)

        pen.setCosmetic(True)

        if not self.route_valid:

            pen.setStyle(
                Qt.PenStyle.DashLine
            )

        painter.setPen(pen)

        painter.setBrush(
            Qt.BrushStyle.NoBrush
        )

        painter.drawPath(self.path())

