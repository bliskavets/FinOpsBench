import argparse

from tools_augmented import (
    get_beginning_balance,
    compute_ending_balance_from_components,
    compute_percentage_change,
)


def main(output_path: str) -> str:
    """Derive the growth rate in the balance of unrecognized tax benefits
    during fiscal year 2011 using the *augmented* tool-set.

    The calculation intentionally follows a multi-hop route:
        1. Retrieve the beginning balance for 2011.
        2. Reconstruct the ending balance by summing all signed components
           (rather than reading the stored ending balance directly).
        3. Compute the percentage change with financial half-up rounding to
           one decimal place.
        4. Persist the answer to *output_path* and return it.
    """

    # Step 1: beginning balance via direct look-up tool
    beginning_2011 = get_beginning_balance(2011)

    # Step 2: derive ending balance from granular components (multi-hop path)
    ending_2011 = compute_ending_balance_from_components(2011)

    # Step 3: percentage growth, one decimal place
    growth_rate = compute_percentage_change(beginning_2011, ending_2011, decimals=1)

    # Step 4: write & return
    with open(output_path, "w") as fp:
        fp.write(growth_rate)

    return growth_rate


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be saved")
    args = parser.parse_args()
    main(args.output)