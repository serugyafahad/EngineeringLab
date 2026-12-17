from dataclasses import dataclass, field


@dataclass(frozen=True)
class Component:
    name: str
    kind: str
    value: str
    terminals: tuple[str, ...]


@dataclass(frozen=True)
class Connection:
    start: str
    end: str


@dataclass
class Circuit:

    components: list[Component] = field(
        default_factory=list
    )

    connections: list[Connection] = field(
        default_factory=list
    )

    junctions: set[str] = field(
        default_factory=set
    )

    def endpoints(self):

        result = set(self.junctions)

        for component in self.components:

            result.update(
                component.terminals
            )

        return result

    def add_component(self, component):

        if any(
            c.name.upper() == component.name.upper()
            for c in self.components
        ):

            raise ValueError(
                f"Duplicate component: {component.name}"
            )

        if set(component.terminals) & self.endpoints():

            raise ValueError(
                "Duplicate terminal identity"
            )

        self.components.append(component)

    def add_connection(self, start, end):

        endpoints = self.endpoints()

        if start not in endpoints:

            raise ValueError(
                f"Unknown endpoint: {start}"
            )

        if end not in endpoints:

            raise ValueError(
                f"Unknown endpoint: {end}"
            )

        if start == end:

            raise ValueError(
                "Cannot connect an endpoint to itself"
            )

        connection = Connection(start, end)

        reverse = Connection(end, start)

        if (
            connection not in self.connections
            and reverse not in self.connections
        ):

            self.connections.append(connection)

