from dataclasses import dataclass


SWITCH_LIBRARY = {
    "S": ("SPST switch", "0", ""),
    "ST": ("Toggle switch", "0", ""),

    "SNO": ("NO push-button contact", "0", ""),
    "SNC": ("NC push-button contact", "1", ""),

    "SRNO": ("NO reed contact", "0", ""),
    "SRNC": ("NC reed contact", "1", ""),

    "SLNO": ("NO limit contact", "0", ""),
    "SLNC": ("NC limit contact", "1", ""),

    "SSNO": ("NO slide switch", "0", ""),
    "SSNC": ("NC slide switch", "1", ""),

    "SF": ("Foot switch contact", "0", ""),
    "SK": ("Key switch contact", "0", ""),
    "SE": ("Emergency-stop contact", "1", "")
}


VARIABLE_LIBRARY = {
    "RV": ("Variable resistor", "1k", chr(937)),
    "RT": ("Adjustable trimmer", "1k", chr(937)),
    "RD": ("Resistance decade box", "1k", chr(937))
}


def is_switch(kind):
    return kind in SWITCH_LIBRARY


def is_variable(kind):
    return kind in VARIABLE_LIBRARY


def normalize_state(value):

    value = str(value).strip().lower()

    if value in ("1", "on", "closed", "close"):
        return "1"

    if value in ("0", "off", "open"):
        return "0"

    raise ValueError(
        "Switch state must be Open/Closed or 0/1."
    )


def state_text(value):

    return (
        "Closed"
        if normalize_state(value) == "1"
        else "Open"
    )


@dataclass(frozen=True)
class SwitchConfiguration:

    poles: int = 1
    throws: int = 1
    center_off: bool = False

    def __post_init__(self):

        if not 1 <= self.poles <= 16:
            raise ValueError("Invalid pole count.")

        if not 1 <= self.throws <= 12:
            raise ValueError("Invalid throw count.")

    @property
    def terminal_count(self):

        return self.poles * (self.throws + 1)

    def connections(self, position):

        if type(position) is not int:

            raise ValueError(
                "Switch position must be an integer."
            )

        if position == 0:

            if self.throws == 1 or self.center_off:

                return ()

            raise ValueError(
                "This switch has no OFF position."
            )

        if not 1 <= position <= self.throws:

            raise ValueError(
                "Invalid switch position."
            )

        return tuple(
            (
                pole * (self.throws + 1),
                pole * (self.throws + 1) + position
            )
            for pole in range(self.poles)
        )


def dip_connections(states):

    return tuple(
        (2 * index, 2 * index + 1)
        for index, state in enumerate(states)
        if normalize_state(state) == "1"
    )


def potentiometer_resistances(total, position):

    import sympy as sp

    total = sp.Rational(str(total))
    position = sp.Rational(str(position))

    if total <= 0:

        raise ValueError(
            "Total resistance must be positive."
        )

    if not 0 <= position <= 1:

        raise ValueError(
            "Wiper position must be between 0 and 1."
        )

    return (
        sp.simplify(total * position),
        sp.simplify(total * (1 - position))
    )

