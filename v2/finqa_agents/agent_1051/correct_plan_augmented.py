import argparse
import tools_augmented as tools

"""
correct_plan_augmented.py
---------------------------------
Reference implementation of the multi-hop reasoning chain that an
agent should be able to discover in the *augmented* synthetic
environment.  The script demonstrates how the available high-level
tools can be composed to arrive at the answer for the following
question:

    "What is the ROI of an investment in UPS in 2004 and sold in 2006?"

The logic purposefully takes multiple hops even though a shorter path
would be possible; this mirrors the type of reasoning we expect from a
competent agent navigating a richer tool-space.
"""

# ---------------------------------------------------------------------------
# Constants defining the task
# ---------------------------------------------------------------------------
COMPANY_NAME = "United Parcel Service Inc."
PURCHASE_YEAR = 2004  # buy at the end of 2004
SALE_YEAR = 2006      # sell at the end of 2006


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Resolve the company name to its primary ticker symbol.
    ticker = tools.lookup_ticker_by_company_name(COMPANY_NAME)

    # 2️⃣  Retrieve year-end closing prices for the purchase and sale years.
    purchase_price = tools.get_year_end_price(ticker, PURCHASE_YEAR)
    sale_price = tools.get_year_end_price(ticker, SALE_YEAR)

    # 3️⃣  Compute the return-on-investment using the dedicated helper.
    answer = tools.calculate_roi(purchase_price, sale_price)

    # 4️⃣  Persist the answer so the evaluation harness can verify it.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()