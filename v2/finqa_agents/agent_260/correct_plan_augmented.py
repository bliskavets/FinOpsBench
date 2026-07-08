import argparse
from pathlib import Path

from tools_augmented import (
    list_instruments_by_interest_type,
    filter_instruments_by_year,
    get_instrument_ids_linked_to_proceeds,
    sum_instrument_amounts,
    get_proceeds_amount,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the computed answer will be written"
    )
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1) Retrieve every floating-rate debt instrument in the database
    # --------------------------------------------------------------
    floating_instruments = list_instruments_by_interest_type("floating")

    # ----------------------------------------------------------------------
    # 2) Keep only those that mature in either 2015 or 2016 (question’s scope)
    # ----------------------------------------------------------------------
    target_years = [2015, 2016]
    floating_15_16 = filter_instruments_by_year(floating_instruments, target_years)

    # ---------------------------------------------------------------------------
    # 3) Further restrict to instruments that actually contribute to *net proceeds*
    #    (avoids including any noise instruments with the same years)
    # ---------------------------------------------------------------------------
    net_proceeds_instrument_ids = set(
        get_instrument_ids_linked_to_proceeds("net proceeds")
    )
    relevant_instruments = [
        inst for inst in floating_15_16 if inst["id"] in net_proceeds_instrument_ids
    ]

    if not relevant_instruments:
        raise RuntimeError(
            "No floating-rate instruments due 2015/2016 linked to net proceeds were found."
        )

    # -------------------------------------------------------------
    # 4) Sum their notional amounts (stored in millions of USD)
    # -------------------------------------------------------------
    floating_total = sum_instrument_amounts(relevant_instruments)

    # ----------------------------------------
    # 5) Fetch the overall *net proceeds* pool
    # ----------------------------------------
    net_proceeds_total = get_proceeds_amount("net proceeds")

    # -----------------------------------------
    # 6) Compute the requested percentage figure
    # -----------------------------------------
    answer = calculate_percentage(floating_total, net_proceeds_total, precision=2)

    # -------------------
    # 7) Persist the answer
    # -------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()