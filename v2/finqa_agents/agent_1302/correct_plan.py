import argparse
from tools import (
    get_data_center_change_2014_2013,
    get_data_center_change_2013_2012,
    compute_difference,
)


def main():
    parser = argparse.ArgumentParser(description="Execute the correct plan to answer the question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Retrieve the individual percentage-point changes via the provided tools (two separate hops).
    change_2014_2013 = get_data_center_change_2014_2013()
    change_2013_2012 = get_data_center_change_2013_2012()

    if change_2014_2013 is None or change_2013_2012 is None:
        raise ValueError("Failed to retrieve one or both required values from the database.")

    # Step 2: Compute the difference in percentage points (third hop / computation step).
    diff = compute_difference(change_2014_2013, change_2013_2012)

    # Step 3: Convert to a clean string representation.
    answer: str
    if diff.is_integer():
        answer = str(int(diff))
    else:
        # Keep as string but trimmed of trailing zeros if float is something like 1.0
        answer = str(diff).rstrip("0").rstrip(".") if isinstance(diff, float) else str(diff)

    # Step 4: Persist the answer to the designated output file.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
