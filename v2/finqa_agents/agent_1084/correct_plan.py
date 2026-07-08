import argparse
from typing import List

# Import the high-level tools exposed to the agent environment
from tools import get_plants_by_reactor_type, get_capacity_for_plant


def compute_total_boiling_capacity() -> int:
    """Helper that stitches the available tools together to obtain the answer.

    Strategy (must mirror what a competent agent would do):
        1. Ask for every plant whose reactor type is *boiling water*.
        2. For each plant returned, query its MW capacity individually.
        3. Sum the individual capacities to obtain the fleet total.
    This purposely requires multiple tool calls – one to get the list and one
    per plant – so that an agent must perform multi-hop reasoning.
    """
    # Step 1 – discover the relevant plants
    bw_plants: List[str] = get_plants_by_reactor_type("boiling water")

    # Step 2 – fetch capacities one-by-one
    capacities = []
    for plant in bw_plants:
        cap = get_capacity_for_plant(plant)
        if cap is None:
            # In a real setting we might raise; here we just skip.
            continue
        capacities.append(cap)

    # Step 3 – aggregate
    return sum(capacities)


def main():
    parser = argparse.ArgumentParser(description="Compute total MW capacity of boiling water reactors")
    parser.add_argument("--output", required=True, help="File to save the answer")
    args = parser.parse_args()

    total_capacity = compute_total_boiling_capacity()

    # Persist the result as a plain string so the evaluation harness can read it.
    with open(args.output, "w") as fp:
        fp.write(str(total_capacity))


if __name__ == "__main__":
    main()