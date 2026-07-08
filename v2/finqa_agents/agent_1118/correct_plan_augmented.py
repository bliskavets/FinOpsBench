import argparse

# Augmented tool-set that sits on top of the *richer* SQLite schema
import tools_augmented as tools

"""
correct_plan_augmented.py
-----------------------------------------------------------------------
Reference implementation that walks through the *augmented* toolkit to
answer the benchmark question:

    "As of December 31, 2015 what percent of the total minimum lease
     payments was due in 2016?"

The augmented database/tool layer purposefully splits information across
multiple tables and categories.  The required reasoning chain is:

  1. Retrieve the 2016 operating-lease scheduled payment.
  2. Retrieve the 2016 capital-lease scheduled payment.
     – OR – obtain the two figures in one hop via
       `get_total_scheduled_payment_for_year` (still internally multi-hop).
  3. Fetch the *aggregate* operating-lease total minimum payments.  Note
     that the summary table contains several categories; we must pick
     the correct one ("total_minimum_payments").
  4. Repeat step 3 for capital leases.
  5. Combine and compute the requested percentage.

No agentic behaviour here – just deterministic Python that demonstrates
one valid solution path an autonomous agent could follow with the same
APIs.
-----------------------------------------------------------------------"""

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2 – obtain the *scheduled* 2016 payments for both lease types
    # ------------------------------------------------------------------
    # Slightly higher-level helper that itself performs two internal hops
    # (one per lease type).
    due_2016_mn = tools.get_total_scheduled_payment_for_year(
        "2016", ["operating", "capital"]
    )  # returns float (millions)

    # ------------------------------------------------------------------
    # Step 3 & 4 – fetch the *aggregate* totals from the summary table
    # ------------------------------------------------------------------
    total_operating_mn = tools.get_payment_summary_amount(
        "operating", "total_minimum_payments"
    )
    total_capital_mn = tools.get_payment_summary_amount(
        "capital", "total_minimum_payments"
    )
    grand_total_mn = total_operating_mn + total_capital_mn

    # ------------------------------------------------------------------
    # Step 5 – percentage calculation
    # ------------------------------------------------------------------
    percent_due_2016 = (due_2016_mn / grand_total_mn) * 100.0
    answer = f"{percent_due_2016:.1f}%"  # one decimal place

    # Persist for downstream test harness
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
