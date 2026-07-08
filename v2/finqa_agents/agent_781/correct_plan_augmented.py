import argparse
from typing import List

from tools_augmented import list_ship_names_for_cruise_line, get_ship_spec


def compute_average_berth_capacity(cruise_line: str) -> int:
    """Compute average of *berth_capacity* for every ship of *cruise_line*.

    Multi-hop logic with augmented tools:
      1. Retrieve ship names for the cruise line (list_ship_names_for_cruise_line).
      2. For each ship fetch its "berth_capacity" spec (get_ship_spec).
      3. Average the numeric capacities.
    """
    # Hop 1 – discover the fleet
    ship_names: List[str] = list_ship_names_for_cruise_line(cruise_line)
    if not ship_names:
        raise ValueError(f"Cruise line '{cruise_line}' not found or has no ships.")

    # Hop 2 – gather berth capacities one ship at a time
    capacities: List[int] = []
    for ship in ship_names:
        cap = get_ship_spec(ship, "berth_capacity")
        if cap is None:
            raise ValueError(f"Missing berth_capacity spec for ship '{ship}'.")
        if not isinstance(cap, int):
            raise TypeError(f"Expected integer berth_capacity, got {cap!r} for '{ship}'.")
        capacities.append(cap)

    # Compute arithmetic mean (integer)
    return sum(capacities) // len(capacities)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # We know both Mein Schiff 1 & 2 belong to TUI Cruises from the scenario.
    avg_capacity = compute_average_berth_capacity("TUI Cruises")

    with open(args.output, "w") as fh:
        fh.write(str(avg_capacity))


if __name__ == "__main__":
    main()
