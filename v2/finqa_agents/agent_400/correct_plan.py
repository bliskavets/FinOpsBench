import argparse
from typing import List

from tools import (
    list_aircraft_types_by_manufacturer,
    get_avg_seating_capacity_by_aircraft_type,
)


def compute_average_capacity_for_airbus() -> int:
    """Compute average seating capacity for Airbus aircraft in the fleet DB."""

    # 1. Discover all Airbus aircraft types that appear in the database.
    airbus_types: List[str] = list_aircraft_types_by_manufacturer("airbus")
    if not airbus_types:
        raise RuntimeError("No Airbus aircraft found in database – cannot answer question.")

    # 2. For each Airbus aircraft type, obtain its average seating capacity.
    capacities: List[int] = []
    for ac_type in airbus_types:
        cap = get_avg_seating_capacity_by_aircraft_type(ac_type)
        if cap is None:
            # If for some reason the capacity is missing, we skip it (robustness) –
            # but in this dataset every Airbus entry has a capacity, so we enforce presence.
            raise RuntimeError(f"Missing capacity for aircraft type: {ac_type}")
        capacities.append(cap)

    # 3. Compute the arithmetic mean and round to nearest whole number.
    average_capacity: float = sum(capacities) / len(capacities)
    return int(round(average_capacity))


def main():
    parser = argparse.ArgumentParser(description="Correct plan to solve the Airbus average capacity question using tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer_int: int = compute_average_capacity_for_airbus()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()