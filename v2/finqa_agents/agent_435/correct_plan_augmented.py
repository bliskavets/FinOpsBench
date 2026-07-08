import argparse
from tools_augmented import (
    find_repurchase_programs,
    get_transactions_for_program,
    calculate_cash_for_transactions,
    dollars_to_millions,
)


def main(output_path: str):
    """Compute total cash (in millions) used for stock repurchases in Nov-2005
    using the high-level tools from *tools_augmented.py*.
    """

    # ------------------------------------------------------------------
    # 1. Locate the repurchase programme that was announced in Nov-2005.
    # ------------------------------------------------------------------
    nov_programs = find_repurchase_programs("2005-11-01", "2005-11-30")
    if not nov_programs:
        raise RuntimeError("No repurchase programme announced in Nov-2005 found")

    # The scenario has exactly one such programme, but we keep the code
    # generic in case multiple are returned.
    total_cash_dollars = 0.0

    for prog in nov_programs:
        prog_id = prog["program_id"]

        # --------------------------------------------------------------
        # 2. Pull individual repurchase transactions executed in Nov-2005
        #    under this programme.
        # --------------------------------------------------------------
        txns = get_transactions_for_program(prog_id, "2005-11-01", "2005-11-30")

        # --------------------------------------------------------------
        # 3. Convert the list of daily transactions into total dollars.
        # --------------------------------------------------------------
        cash_dollars = calculate_cash_for_transactions(txns)
        total_cash_dollars += cash_dollars

    # ------------------------------------------------------------------
    # 4. Express the aggregate figure in *millions* (rounded to 1 decimal).
    # ------------------------------------------------------------------
    total_cash_millions = dollars_to_millions(total_cash_dollars, ndigits=1)

    # ------------------------------------------------------------------
    # 5. Persist the answer.
    # ------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(total_cash_millions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct augmented plan – compute Nov-2005 repurchase cash (millions)"
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()
    main(args.output)
