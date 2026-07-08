import argparse

# Import the abstractions (tools) to interact with the synthetic database
from tools import (
    get_increase_impact,
    get_decrease_impact,
    compute_ratio,
)


def main(output_path: str):
    """Derive the requested 2018 ratio using the provided tools and persist it.

    Steps followed:
    1. Pull the 10%‐shock impacts for 2018 via the dedicated helper tools that
       shield us from direct SQL access.
    2. Compute the ratio (increase impact ÷ decrease impact) using the helper
       that handles rounding & zero-division safety.
    3. Persist the answer (as a string) to the designated output file so that
       downstream evaluation scripts can compare it byte-for-byte.
    """

    # 1. Retrieve the two required numbers (in millions of USD)
    inc_impact_2018 = get_increase_impact(2018)  # expected: -91.3
    dec_impact_2018 = get_decrease_impact(2018)  # expected:  82.5

    # 2. Compute the ratio and round to a single decimal place per disclosure
    ratio = compute_ratio(inc_impact_2018, dec_impact_2018, precision=1)

    # 3. Store result
    with open(output_path, "w", encoding="utf-8") as f:
        # Ensure formatting with one decimal place (e.g., "-1.1")
        f.write(f"{ratio:.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2018 ratio using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    main(args.output)
