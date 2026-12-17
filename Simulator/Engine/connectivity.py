from dataclasses import dataclass

from .circuit import Circuit


class UnionFind:

    def __init__(self, endpoints):

        self.parent = {
            point: point
            for point in endpoints
        }

        self.rank = {
            point: 0
            for point in endpoints
        }

    def find(self, point):

        while self.parent[point] != point:

            self.parent[point] = (
                self.parent[self.parent[point]]
            )

            point = self.parent[point]

        return point

    def union(self, a, b):

        root_a = self.find(a)
        root_b = self.find(b)

        if root_a == root_b:
            return

        if self.rank[root_a] < self.rank[root_b]:

            root_a, root_b = root_b, root_a

        self.parent[root_b] = root_a

        if self.rank[root_a] == self.rank[root_b]:

            self.rank[root_a] += 1


@dataclass
class NodeResult:

    endpoint_nodes: dict[str, str]

    nodes: dict[str, list[str]]

    degree: dict[str, int]

    has_ground: bool

    def node_of(self, endpoint):

        return self.endpoint_nodes[endpoint]


def identify_nodes(circuit: Circuit):

    endpoints = circuit.endpoints()

    union = UnionFind(endpoints)

    degree = {
        point: 0
        for point in endpoints
    }

    # Merge endpoints joined by ideal wires.

    for connection in circuit.connections:

        union.union(
            connection.start,
            connection.end
        )

        degree[connection.start] += 1
        degree[connection.end] += 1

    # Every ground symbol represents node 0.

    grounds = [
        terminal
        for component in circuit.components
        if component.kind == "GND"
        for terminal in component.terminals
    ]

    if grounds:

        for terminal in grounds[1:]:

            union.union(
                grounds[0],
                terminal
            )

    ground_root = (
        union.find(grounds[0])
        if grounds else None
    )

    groups = {}

    for endpoint in sorted(endpoints):

        root = union.find(endpoint)

        groups.setdefault(
            root, []
        ).append(endpoint)

    root_names = {}

    if ground_root is not None:

        root_names[ground_root] = "0"

    counter = 1

    # Deterministic node numbering.

    ordered = sorted(
        groups,
        key=lambda root: groups[root][0]
    )

    for root in ordered:

        if root == ground_root:
            continue

        root_names[root] = f"N{counter}"

        counter += 1

    endpoint_nodes = {}

    nodes = {}

    for root, members in groups.items():

        name = root_names[root]

        nodes[name] = members

        for endpoint in members:

            endpoint_nodes[endpoint] = name

    return NodeResult(
        endpoint_nodes,
        nodes,
        degree,
        bool(grounds)
    )

