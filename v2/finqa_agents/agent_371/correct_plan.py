import argparse
from tools import get_vehicle_count_by_line, get_total_fleet_size


def compute_residential_share() -> str:
    """Compute the residential vehicles share of the total fleet as a percentage string.

    The calculation relies exclusively on the public tool functions exposed in
    *tools.py* – no direct SQL or table parsing is performed here.  This mirrors
    precisely what an agent will have to do when reasoning over the tool API.
    """
    residential_vehicles = get_vehicle_count_by_line("residential")
    total_vehicles = get_total_fleet_size()

    if total_vehicles == 0:
        raise ZeroDivisionError("Total fleet size is zero; cannot compute percentage.")

    percentage = (residential_vehicles / total_vehicles) * 100
    # Format with a single decimal place followed by a percent sign, e.g. "48.1%"
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute residential fleet share and write to output file.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_residential_share()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
