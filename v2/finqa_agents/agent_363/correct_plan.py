import argparse
from pathlib import Path

# Import the tools created in step-3
from tools import (
    fetch_accumulated_oci_value,
    compute_difference,
    compute_percentage_change,
)


def main(output_path: str):
    """Compute the percentage change in accumulated other comprehensive earnings
    (loss) between fiscal-years 2005 and 2006 using the available tools and
    write the formatted answer to *output_path*.
    """
    # 1. Retrieve the relevant values via the database-backed tool.
    value_2005 = fetch_accumulated_oci_value(2005)
    value_2006 = fetch_accumulated_oci_value(2006)

    # 2. (Optional multi-hop) Calculate the absolute change first.
    _ = compute_difference(value_2006, value_2005)  # result not strictly needed later but demonstrates usage

    # 3. Compute the percentage change and format it as a percentage string.
    answer = compute_percentage_change(value_2005, value_2006)

    # 4. Persist the answer so the evaluation script can pick it up.
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan that utilises provided tools to solve the task.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    main(args.output)