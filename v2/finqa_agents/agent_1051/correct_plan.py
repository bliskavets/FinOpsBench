import argparse
import tools

# ---------------------------------------------------------------------------
# correct_plan.py -- Implementation of the *reference* plan for the ROI task
# ---------------------------------------------------------------------------
# This file shows, step-by-step, how an agent *should* combine the available
# high-level tools to arrive at the correct answer.  No hidden shortcuts, no
# hard-coding of the solution – everything is derived by asking the same
# questions the agent is expected to ask.
# ---------------------------------------------------------------------------

COMPANY_NAME = "United Parcel Service Inc."
PURCHASE_DATE = "12/31/04"  # Buy at the close of 2004
SALE_DATE = "12/31/06"      # Sell at the close of 2006


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Retrieve the relevant price points using the dedicated data tool.
    purchase_price = tools.get_price_on_date(COMPANY_NAME, PURCHASE_DATE)
    sale_price = tools.get_price_on_date(COMPANY_NAME, SALE_DATE)

    # 2️⃣  Compute the return-on-investment with the provided helper.
    answer = tools.calculate_roi(purchase_price, sale_price)

    # 3️⃣  Persist the answer so that the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()