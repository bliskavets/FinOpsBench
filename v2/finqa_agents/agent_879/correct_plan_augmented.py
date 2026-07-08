import argparse
from tools_augmented import (
    get_region_id,
    get_door_count,
    get_total_door_count,
)

AS_OF_DATE = "2014-03-29"  # constant taken from the narrative


def compute_percentage(part: int, whole: int) -> str:
    """Return a percentage string rounded to the nearest whole number."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage.")
    pct = round((part / whole) * 100)
    return f"{pct}%"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1) Resolve the internal region identifier for "Asia".
    asia_region_id = get_region_id("Asia")

    # 2) Fetch the wholesale door count for Asia on the fiscal year-end date.
    asia_doors = get_door_count(asia_region_id, AS_OF_DATE)

    # 3) Fetch the *world-wide* door count on the same date.
    total_doors = get_total_door_count(AS_OF_DATE)

    # 4) Convert to percentage (rounded).
    answer = compute_percentage(asia_doors, total_doors)

    # 5) Persist the answer so the evaluation harness can load it.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
