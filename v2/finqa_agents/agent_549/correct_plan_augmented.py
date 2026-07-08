import argparse
from typing import List

# Import ONLY the public tool-APIs that are exposed to the future agent
from tools_augmented import (
    list_expiration_years,
    fetch_contract_ids_by_year,
    get_contract_summary,
    list_term_types_for_contract,
    get_price_for_contract_and_term,
)

###############################################################################
# correct_plan_augmented.py                                                    #
# --------------------------------------------------------------------------- #
# Reference implementation (for evaluation) that solves the task **exclusively**
# through the augmented tool layer.  The reasoning chain intentionally spans   
# several hops so that it mirrors what an autonomous agent will have to do.   #
###############################################################################

def derive_average_exercise_prices_for_year(year: int):
    """Return two lists (put_prices, call_prices) for *average_exercise* terms
    observed in the specified *year*.
    """
    put_prices: List[float] = []
    call_prices: List[float] = []

    # Hop 1 – discover contract ids for the desired expiration year
    contract_ids = fetch_contract_ids_by_year(year)
    if not contract_ids:
        raise RuntimeError(f"No contracts found for expiration year {year}.")

    # Hop 2 – inspect each contract individually to learn its option_type
    for cid in contract_ids:
        summary = get_contract_summary(cid)
        opt_type = summary["option_type"].lower()

        # Hop 3 – check which monetary *term types* are available for this contract
        term_types = [t.lower() for t in list_term_types_for_contract(cid)]
        if "average_exercise" not in term_types:
            # This contract is irrelevant for our calculation – skip it
            continue

        # Hop 4 – fetch the actual numerical price
        price = get_price_for_contract_and_term(cid, "average_exercise")
        if opt_type == "put":
            put_prices.append(price)
        elif opt_type == "call":
            call_prices.append(price)
        # Other option types (swap, collar, etc.) are ignored

    return put_prices, call_prices


def compute_answer() -> str:
    """Answer the question: *Was the average exercise price of 2009 put options
    greater than that of 2009 call options?*  Returns "yes" or "no".
    """

    # Ensure that 2009 is indeed a valid expiration year (defensive programming)
    if 2009 not in list_expiration_years():
        raise RuntimeError("The database does not contain data for 2009 – cannot proceed.")

    put_prices, call_prices = derive_average_exercise_prices_for_year(2009)

    if not put_prices or not call_prices:
        raise RuntimeError("Missing put and/or call price data for 2009 – aborting.")

    # Use the arithmetic mean of all prices discovered for each side
    avg_put_price = sum(put_prices) / len(put_prices)
    avg_call_price = sum(call_prices) / len(call_prices)

    return "yes" if avg_put_price > avg_call_price else "no"


def main():
    parser = argparse.ArgumentParser(description="Reference solution using augmented tools only.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_answer().strip()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
