from heapq import heappush, heappop
from itertools import count

from PySide6.QtCore import QPointF, QRectF

from Simulator.components import GRID


STEP = GRID / 2

CLEARANCE = 3

BEND_COST = 2.5

MAX_EXPANSIONS = 6000

SEARCH_MARGIN = 12


DIRECTIONS = (
    (1, 0),
    (0, 1),
    (-1, 0),
    (0, -1)
)


def grid_key(point):

    return (
        round(point.x() / STEP),
        round(point.y() / STEP)
    )


def grid_point(key):

    return QPointF(
        key[0] * STEP,
        key[1] * STEP
    )


def manhattan(a, b):

    return (
        abs(a[0] - b[0]) +
        abs(a[1] - b[1])
    )


def component_obstacles(components):

    obstacles = []

    for component in components:

        rect = component.mapToScene(
            component.shape()
        ).boundingRect()

        rect = rect.adjusted(
            -CLEARANCE,
            -CLEARANCE,
            CLEARANCE,
            CLEARANCE
        )

        obstacles.append(
            (component, rect)
        )

    return obstacles


def segment_clear(a, b, obstacles, ignore=None):

    segment = QRectF(a, b).normalized()

    segment = segment.adjusted(
        -0.05, -0.05, 0.05, 0.05
    )

    for component, rect in obstacles:

        if component is ignore:
            continue

        if rect.intersects(segment):
            return False

    return True


def terminal_exit(terminal):

    component = terminal.component

    pin = terminal.position()

    if component.kind == "GND":

        local_direction = QPointF(0, -1)

    elif terminal.index == 0:

        local_direction = QPointF(-1, 0)

    else:

        local_direction = QPointF(1, 0)

    direction = (
        component.mapToScene(local_direction)
        - component.mapToScene(QPointF(0, 0))
    )

    dx = round(direction.x())
    dy = round(direction.y())

    return QPointF(
        pin.x() + dx * GRID,
        pin.y() + dy * GRID
    )


def simplify_points(points):

    result = []

    for point in points:

        point = QPointF(point)

        if result and point == result[-1]:
            continue

        while len(result) >= 2:

            a, b = result[-2:]

            same_x = a.x() == b.x() == point.x()

            same_y = a.y() == b.y() == point.y()

            forward = (
                (b.x() - a.x()) *
                (point.x() - b.x()) +
                (b.y() - a.y()) *
                (point.y() - b.y())
            ) >= 0

            if (same_x or same_y) and forward:

                result.pop()

            else:

                break

        result.append(point)

    return result


def astar(start, end, obstacles, vertical=False):

    source = grid_key(start)
    target = grid_key(end)

    if source == target:

        return [grid_point(source)]

    low_x = min(source[0], target[0]) - SEARCH_MARGIN

    high_x = max(source[0], target[0]) + SEARCH_MARGIN

    low_y = min(source[1], target[1]) - SEARCH_MARGIN

    high_y = max(source[1], target[1]) + SEARCH_MARGIN

    queue = []

    sequence = count()

    initial = (source[0], source[1], -1)

    costs = {initial: 0}

    parents = {initial: None}

    heappush(
        queue,
        (
            manhattan(source, target),
            next(sequence),
            0,
            initial
        )
    )

    expanded = 0

    directions = (
        (1, 3, 0, 2)
        if vertical
        else (0, 2, 1, 3)
    )

    edge_cache = {}

    while queue and expanded < MAX_EXPANSIONS:

        _, _, cost, state = heappop(queue)

        if cost != costs.get(state):

            continue

        x, y, previous_direction = state

        if (x, y) == target:

            path = []

            current = state

            while current is not None:

                path.append(
                    grid_point(current[:2])
                )

                current = parents[current]

            return simplify_points(
                list(reversed(path))
            )

        expanded += 1

        for direction in directions:

            dx, dy = DIRECTIONS[direction]

            nx = x + dx
            ny = y + dy

            if not (
                low_x <= nx <= high_x
                and low_y <= ny <= high_y
            ):

                continue

            edge = tuple(sorted(
                ((x, y), (nx, ny))
            ))

            if edge not in edge_cache:

                edge_cache[edge] = segment_clear(
                    grid_point((x, y)),
                    grid_point((nx, ny)),
                    obstacles
                )

            if not edge_cache[edge]:

                continue

            turn = (
                previous_direction != -1
                and previous_direction != direction
            )

            new_cost = (
                cost + 1 +
                (BEND_COST if turn else 0)
            )

            neighbour = (nx, ny, direction)

            if new_cost >= costs.get(
                neighbour, float("inf")
            ):

                continue

            costs[neighbour] = new_cost

            parents[neighbour] = state

            priority = (
                new_cost +
                manhattan((nx, ny), target)
            )

            heappush(
                queue,
                (
                    priority,
                    next(sequence),
                    new_cost,
                    neighbour
                )
            )

    return None


def smart_route(
    start,
    destination,
    components,
    waypoints=(),
    vertical=False,
    end=None
):

    obstacles = component_obstacles(
        components
    )

    start_pin = start.position()

    start_exit = terminal_exit(start)

    if not segment_clear(
        start_pin,
        start_exit,
        obstacles,
        ignore=start.component
    ):

        return None

    if end is not None:

        end_pin = end.position()

        end_exit = terminal_exit(end)

        if not segment_clear(
            end_pin,
            end_exit,
            obstacles,
            ignore=end.component
        ):

            return None

    else:

        end_pin = QPointF(destination)

        end_exit = grid_point(
            grid_key(destination)
        )

    anchors = [
        start_exit,
        *[
            grid_point(grid_key(p))
            for p in waypoints
        ],
        end_exit
    ]

    points = [start_pin, start_exit]

    for a, b in zip(anchors, anchors[1:]):

        section = astar(
            a, b, obstacles, vertical
        )

        if section is None:

            return None

        points.extend(section)

    if end is not None:

        points.append(end_pin)

    return simplify_points(points)

