import argparse
from typing import List

# Import the high-level tools that give controlled access to the database
from tools import list_ships_for_cruise_line, get_ship_capacity


def compute_average_capacity(cruise_line: str) -> int:
    """Return the average berth capacity for all ships of *cruise_line*.

    The logic intentionally uses multiple tool calls ("multi-hop"):
    1. list_ships_for_cruise_line – discover the relevant ships.
    2. get_ship_capacity –   obtain capacity for each ship individually.
    3. Aggregate & average the numbers in plain Python.
    """
    # Hop 1 – find the ships that belong to the requested cruise line
    ship_names: List[str] = list_ships_for_cruise_line(cruise_line)
    if not ship_names:
        raise ValueError(f"Cruise line '{cruise_line}' not found or has no ships registered.")

    # Hop 2 – fetch capacities one ship at a time
    capacities = [get_ship_capacity(ship) for ship in ship_names]

    if any(cap == 0 for cap in capacities):
        # 0 indicates an unknown ship in our synthetic DB; fail loudly so we notice.
        raise ValueError("One or more ships have an undefined capacity in the database.")

    # Calculate the arithmetic mean (integer division because capacities are ints)
    return sum(capacities) // len(capacities)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # The specific task: average capacity of Mein Schiff 1 & 2 – both belong to TUI Cruises.
    average_capacity = compute_average_capacity("TUI Cruises")

    # Persist result as a plain string so the test harness can read it easily
    with open(args.output, "w") as f:
        f.write(str(average_capacity))


if __name__ == "__main__":
    main()
