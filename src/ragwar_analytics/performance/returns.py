"""Educational return utilities; not GIPS-compliant performance reporting."""


def simple_return(beginning_value: float, ending_value: float) -> float:
    """Compute holding-period return for a period with no external cash flows.

    Raises ValueError when a beginning value is non-positive.
    """
    if beginning_value <= 0:
        raise ValueError("beginning_value must be positive")
    return (ending_value - beginning_value) / beginning_value
