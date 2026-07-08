import argparse

# Import the abstractions (tools) that sit on top of the database
from tools import (
    get_payment_amount_for_year,
    get_total_future_minimum_payments,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the lease payment scheduled within the next 12 months.
    #    In the disclosure schedule, the first line (year 2004) represents
    #    the cash outflow that will occur in the upcoming fiscal year.
    # ------------------------------------------------------------------
    upcoming_12m_payment_thousands = get_payment_amount_for_year(
        lessee="Entergy Louisiana",
        unit="Waterford 3",
        payment_year="2004",  # first fiscal year column represents next‐12-months amount
    )

    # ------------------------------------------------------------------
    # 2. Retrieve the aggregate of all future minimum lease payments.
    # ------------------------------------------------------------------
    total_future_payments_thousands = get_total_future_minimum_payments(
        lessee="Entergy Louisiana", unit="Waterford 3"
    )

    # ------------------------------------------------------------------
    # 3. Compute the proportion that will mature inside the next year.
    #    The question wants the figure expressed as a percentage of the
    #    total future minimum lease payments.
    # ------------------------------------------------------------------
    portion_pct = (
        upcoming_12m_payment_thousands / total_future_payments_thousands
    ) * 100

    # Round to one decimal place, mirroring typical financial-statement
    # presentation.
    portion_pct_rounded = round(portion_pct, 1)

    # ------------------------------------------------------------------
    # 4. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(f"{portion_pct_rounded}%")


if __name__ == "__main__":
    main()