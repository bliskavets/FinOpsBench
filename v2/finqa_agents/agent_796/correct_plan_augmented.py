import argparse

from tools_augmented import (
    list_repurchase_programs_by_approval_year,
    list_transactions_for_program,
    sum_transaction_costs,
    dollars_to_millions,
)


# ---------------------------------------------------------------------------
#                         CORE BUSINESS LOGIC
# ---------------------------------------------------------------------------

def treasury_stock_increase_q4_2016() -> float:
    """Compute the increase in treasury stock (in millions USD) caused by
    market repurchases executed during the last three months (Q4) of 2016.

    Steps
    -----
    1. Identify the repurchase program approved in 2016 (there is exactly one
       in the synthetic DB).
    2. Collect all market repurchase transactions for that program in the
       window 2016-10-01 through 2016-12-31.
    3. Sum the cash outflow (shares × price) across those transactions.
    4. Convert the amount to millions of dollars and round to one decimal place
       to match reporting conventions.
    """

    # 1. Fetch the 2016 programme ID.
    programs_2016 = list_repurchase_programs_by_approval_year(2016)
    if not programs_2016:
        raise RuntimeError("No repurchase program found for 2016 – DB corrupted?")

    program_id, _program_name = programs_2016[0]  # first (and only) 2016 programme

    # 2. Grab Q4-2016 transactions (inclusive date range).
    txns_q4_2016 = list_transactions_for_program(
        program_id=program_id,
        start_date="2016-10-01",
        end_date="2016-12-31",
    )

    # 3. Aggregate cash paid.
    total_cost_usd = sum_transaction_costs(txns_q4_2016)

    # 4. Convert to millions and round.
    total_cost_musd = dollars_to_millions(total_cost_usd)
    return round(total_cost_musd, 1)


# ---------------------------------------------------------------------------
#                                 CLI ENTRY
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = treasury_stock_increase_q4_2016()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
