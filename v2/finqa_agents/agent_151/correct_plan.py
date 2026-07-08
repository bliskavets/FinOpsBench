import argparse

# Import the high-level helper tools we created in step 3
from tools import (
    list_available_guarantee_types,
    get_balance_for_guarantee,
    compute_percentage_change,
)


def main() -> None:
    """Compute the % change for the *stable value protection* guarantee.

    This script demonstrates the *reference* chain-of-thought an agent might
    follow using the available tools:

      1. Discover which guarantee types exist (list_available_guarantee_types).
      2. Select the specific guarantee of interest.
      3. Retrieve the 2013 balance for that guarantee.
      4. Retrieve the 2012 balance for that guarantee.
      5. Compute the percentage change between the two figures.
      6. Persist the answer to the path supplied via --output.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Reference solution that utilises the provided abstraction tools "
            "to compute the required percentage change."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Identify relevant guarantee type
    # ------------------------------------------------------------------
    GUARANTEE_OF_INTEREST = "stable value protection"

    available = list_available_guarantee_types()
    if GUARANTEE_OF_INTEREST not in available:
        raise RuntimeError(
            f"Expected guarantee type '{GUARANTEE_OF_INTEREST}' not present in the DB."
        )

    # ------------------------------------------------------------------
    # 2️⃣  Fetch the balances for 2013 and 2012
    # ------------------------------------------------------------------
    balance_2013 = get_balance_for_guarantee(GUARANTEE_OF_INTEREST, 2013)
    balance_2012 = get_balance_for_guarantee(GUARANTEE_OF_INTEREST, 2012)

    # ------------------------------------------------------------------
    # 3️⃣  Compute the percentage change (rounded to 1 decimal place)
    # ------------------------------------------------------------------
    answer_str = compute_percentage_change(balance_2013, balance_2012, precision=1)

    # ------------------------------------------------------------------
    # 4️⃣  Output the result so downstream evaluation can compare it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
