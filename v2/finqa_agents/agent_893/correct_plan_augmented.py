import argparse

from tools_augmented import (
    get_share_class_id_by_name,
    get_year_end_balance,
    calculate_percentage,
)


def main(output_path: str):
    """Derive the balance of Class A common stock as a percentage of
    Class B common stock for year-end 2017 using only the high-level
    helper tools exposed in *tools_augmented.py*.
    """

    target_year = 2017

    # ------------------------------------------------------------------
    # 1. Resolve the internal numeric identifiers for the two share classes
    #    involved in the computation.
    # ------------------------------------------------------------------
    class_a_id = get_share_class_id_by_name("Class A")
    class_b_id = get_share_class_id_by_name("Class B")

    # ------------------------------------------------------------------
    # 2. Query the year-end balances for the chosen year.
    # ------------------------------------------------------------------
    class_a_balance = get_year_end_balance(class_a_id, target_year)
    class_b_balance = get_year_end_balance(class_b_id, target_year)

    # ------------------------------------------------------------------
    # 3. Convert the two raw integers into the requested percentage string.
    # ------------------------------------------------------------------
    percentage_str = calculate_percentage(class_a_balance, class_b_balance, decimals=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer so that the evaluation harness can pick it up.
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the Class A balance as a percentage of Class B balance (augmented DB version)."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
