import argparse

# Import the abstractions (tools) that interact with the synthetic DB
from tools import (
    get_natural_gas_marketed,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage difference in natural gas marketed volumes between 2010 and 2011 using provided tools."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the computed answer will be written."
    )
    args = parser.parse_args()

    # Step-1: Fetch the marketed volumes for both years via the database abstraction
    volume_2010 = get_natural_gas_marketed(2010)  # baseline (original value)
    volume_2011 = get_natural_gas_marketed(2011)  # comparison (new value)

    # Step-2: Compute the percentage change from 2010 to 2011
    answer = calculate_percentage_change(original_value=volume_2010, new_value=volume_2011)

    # Step-3: Persist the answer so the grading script can read it later
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
