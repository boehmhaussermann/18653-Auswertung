"""Test modes and their default parameters.

To change a default value permanently, edit DEFAULTS below.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TestParameters:
    """All values that control one evaluation run."""

    mode: str

    # Force at which L1 is searched on the mean curve [N]
    target_force: float

    # L2 = L1 - height_difference [mm]
    height_difference: float

    # Acceptance limits: L1 must lie within l1_nominal ± l1_tolerance [mm]
    l1_nominal: float
    l1_tolerance: float

    # Acceptance limits: F2 must lie within f2_nominal ± f2_tolerance [N]
    f2_nominal: float
    f2_tolerance: float

    # A load cycle starts when the force rises above this value [N]
    cycle_threshold: float = 10.0


DEFAULTS: dict[str, TestParameters] = {
    "18651": TestParameters(
        mode="18651",
        target_force=165.0,
        height_difference=5.0,
        l1_nominal=5.9,
        l1_tolerance=0.5,
        f2_nominal=225.0,
        f2_tolerance=25.0,
    ),
    "18653": TestParameters(
        mode="18653",
        target_force=350.0,
        height_difference=5.59,
        l1_nominal=6.9,
        l1_tolerance=0.5,
        f2_nominal=650.0,
        f2_tolerance=25.0,
    ),
}
