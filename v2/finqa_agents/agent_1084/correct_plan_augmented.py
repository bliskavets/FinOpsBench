import argparse
from typing import List

# Import augmented tools
from tools_augmented import (
    list_plants_by_reactor_type,
    get_reactor_capacities_for_plant,
    get_plant_status,
)

def compute_total_active_boiling_water_capacity() -> int:
    """Compute the total MW capacity from *active* boiling-water reactors.

    Multi-hop strategy:
        1. Discover all plants that host at least one **boiling water** reactor
           *and* are flagged as *active* (handled by the default parameter of
           `list_plants_by_reactor_type`).
        2. For each such plant:
               a) Double-check that its status is indeed "active" using
                  `get_plant_status` (defensive but demonstrates an extra hop).
               b) Retrieve the capacities of every reactor unit that belongs to
                  the plant via `get_reactor_capacities_for_plant`.
        3. Sum every capacity obtained in step 2b to arrive at the fleet total.

    The expected correct value – derived from the scenario – is 2 131 MW.
    """
    # Step 1 – obtain candidate plants (already filtered to active by default)
    active_bw_plants: List[str] = list_plants_by_reactor_type("boiling water")

    # Step 2 – per-plant processing
    capacities: List[int] = []
    for plant in active_bw_plants:
        # 2a – verify status (extra hop for pedagogy)
        status = get_plant_status(plant)
        if status != "active":
            # Skip plants that for some reason are not active; defensive guard.
            continue

        # 2b – pull all reactor capacities for this plant and accumulate
        capacities.extend(get_reactor_capacities_for_plant(plant))

    # Step 3 – aggregate
    return sum(capacities)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the total MW capacity of active boiling-water reactors using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    total_capacity = compute_total_active_boiling_water_capacity()

    # Persist the result
    with open(args.output, "w") as fh:
        fh.write(str(total_capacity))


if __name__ == "__main__":
    main()
