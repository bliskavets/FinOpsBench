import argparse

# Import the higher-level abstractions published for the agent.  We fix the
# internals inside ``tools_augmented`` (see modifications there) so that the
# high-level contract remains unchanged – therefore *this* reference solution
# only needs very small adjustments (mostly comments).
from tools_augmented import (
    list_decoy_categories,
    get_credit_card_lines,
    get_total_core_commitments,
    calculate_percentage,
)


def main() -> None:
    """Derive the percentage share of *credit-card lines* in 2017."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer must be stored",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Demonstrate awareness that the DB contains trap rows (decoys).
    # ------------------------------------------------------------------
    _ = list_decoy_categories()  # fetched but not used – ensures function works

    # ------------------------------------------------------------------
    # 2. Retrieve the *part* and the *whole* that we need for the percentage.
    # ------------------------------------------------------------------
    credit_card_2017 = get_credit_card_lines(2017)      # millions USD
    total_core_2017  = get_total_core_commitments(2017) # millions USD

    # ------------------------------------------------------------------
    # 3. Convert to rounded percentage (same style as the annual report).
    # ------------------------------------------------------------------
    answer = calculate_percentage(credit_card_2017, total_core_2017, round_to_int=True)

    # ------------------------------------------------------------------
    # 4. Persist the final answer so that the evaluation harness can pick it up.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
