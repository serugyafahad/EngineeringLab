from Core.mna_solver import number


def normalize_component_value(kind, value):

    text = "".join(str(value).strip().split())

    text = text.replace(chr(181), "u")
    text = text.replace(chr(956), "u")

    units = {
        "R": (chr(937), "ohm"),
        "C": ("F",),
        "L": ("H",),
        "V": ("V",),
        "I": ("A",)
    }

    for suffix in units.get(kind, ()):

        if suffix == "ohm":

            matches = text.lower().endswith(suffix)

        else:

            matches = text.endswith(suffix)

        if matches:

            text = text[:-len(suffix)]
            break

    parsed = number(text)

    if kind in ("R", "C", "L") and parsed <= 0:

        raise ValueError(
            "Passive component values must be positive."
        )

    return text, parsed


def display_component_value(kind, value):

    if kind not in ("C", "L"):

        return str(value)

    text = str(value)

    if text.endswith("u"):

        text = text[:-1] + chr(181)

    return text



# STAGE05_2A_SWITCH_VALUES

from Simulator.Engine.switching import (
    is_switch,
    is_variable,
    normalize_state
)

_original_normalize = normalize_component_value


def normalize_component_value(kind, value):

    if is_switch(kind):

        state = normalize_state(value)

        return state, number(state)

    if is_variable(kind):

        return _original_normalize("R", value)

    return _original_normalize(kind, value)

