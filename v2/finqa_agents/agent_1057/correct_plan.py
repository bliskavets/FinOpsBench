import argparse
from tools import get_doors_for_geography, get_total_wholesale_doors

def compute_europe_door_share(as_of_date: str = "2016-04-02") -> str:
    """Compute the percentage share of European doors within total wholesale doors.

    The function relies exclusively on the public abstraction tools defined in
    tools.py.  No direct SQL access or hard-coded numeric constants are used;
    all figures are retrieved from the database via those tools.
    """

    europe_doors = get_doors_for_geography(as_of_date, "europe")
    total_doors = get_total_wholesale_doors(as_of_date)

    # Convert to percentage, rounding to the nearest whole percent exactly as
    # the disclosure in the scenario does (e.g. 41.666.. -> 42%).
    percentage = round(europe_doors / total_doors * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Solve the wholesale door share question using tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_europe_door_share()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
