import argparse

# Import the high-level tools that were created for the environment
from tools import (
    get_firth_rixson_goodwill,
    get_rti_goodwill,
    calculate_absolute_difference,
)


def main():
    """Follow the correct multi-hop plan to compute the required answer."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be stored"
    )
    args = parser.parse_args()

    # --- Step-1: obtain individual goodwill amounts via dedicated tools ---
    firth_rixson_goodwill = get_firth_rixson_goodwill()
    rti_goodwill = get_rti_goodwill()

    # --- Step-2: compute the absolute difference using a separate arithmetic tool ---
    goodwill_difference = calculate_absolute_difference(
        firth_rixson_goodwill, rti_goodwill
    )

    # --- Step-3: persist the answer as a plain string ---
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(goodwill_difference))


if __name__ == "__main__":
    main()