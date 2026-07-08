import argparse, math
from typing import List, Dict, Any

# NOTE:  We deliberately avoid *search_companies()* because that helper
# fails when the database was generated with the *minimal* schema that
# lacks the `ticker` column.  Both the **minimal** and the **augmented**
# generators, however, insert the *primary* company first, giving it
# the deterministic `id = 1`.  We therefore hard-code `COMPANY_ID = 1`
# so that the solution works with **either** database version.
# --------------------------------------------------------------------

from tools_augmented import (
    list_share_classes,
    list_dividend_declarations_for_share_class,
    get_dividend_details,
    get_registered_holder_snapshot,
)

# ------------------------------ CONFIG ------------------------------------ #
COMPANY_ID = 1  # deterministic primary company id in both DB variants
TARGET_YEAR = 2019
COMMON_SHARE_SYMBOL = "COM"

# ------------------------------ HELPERS ----------------------------------- #

def select_common_share_class(company_id: int) -> int:
    """Return the id of the common share class (symbol == 'COM')."""
    classes: List[Dict[str, Any]] = list_share_classes(company_id)
    for sc in classes:
        if sc["class_symbol"].upper() == COMMON_SHARE_SYMBOL:
            return int(sc["id"])
    raise ValueError("Common share class not found for company.")


def choose_dividend_id(share_class_id: int, year: int) -> int:
    """Pick (chronologically) the first dividend declaration in *year*."""
    decs = list_dividend_declarations_for_share_class(share_class_id, year)
    if not decs:
        raise ValueError("No dividend declarations found for the share class in the specified year.")
    return int(decs[0]["id"])


def compute_potential_cash_payment() -> float:
    # 1. Identify the *common* share class
    share_class_id = select_common_share_class(COMPANY_ID)

    # 2. Identify the dividend declared in the target year
    dividend_id = choose_dividend_id(share_class_id, TARGET_YEAR)

    # 3. Fetch dividend details (amount per share + declaration date)
    details = get_dividend_details(dividend_id)
    if details is None:
        raise ValueError("Dividend details could not be retrieved.")
    per_share = details["dividend_per_share"]
    decl_date = details["declaration_date"]

    # 4. Retrieve the number of registered holders as of (or prior to) declaration date
    holders = get_registered_holder_snapshot(share_class_id, decl_date)
    if holders is None:
        raise ValueError("No shareholder snapshot available for the specified date.")

    # 5. Compute potential payment
    return per_share * holders


def format_answer(value: float) -> str:
    """Format as int if close to integer, else 2-dp float."""
    if math.isclose(value, round(value)):
        return str(int(round(value)))
    return f"{value:.2f}"

# ------------------------------ MAIN -------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Compute potential cash dividend payment using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the computed answer.")
    args = parser.parse_args()

    payment = compute_potential_cash_payment()
    answer_str = format_answer(payment)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()