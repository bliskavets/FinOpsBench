import argparse

# Import the public tools that an external agent would have access to
from tools_augmented import (
    find_company_id_by_symbol,
    get_period_id,
    fetch_high_price,
    fetch_dividend,
    greater_than,
    boolean_and,
)


def derive_answer() -> str:
    """Compose the augmented-tool chain to answer the question.

    Question (paraphrased):
        Was *both* the quarterly high share-price *and* the dividend paid per
        share for the 1st quarter of FY-2011 higher than those of the 4th
        quarter for the same fiscal year (company VNO)?

    Plan (fully expressed through the publicly exposed tools):
        1. Resolve the internal company_id for ticker "VNO".
        2. Obtain the fiscal_period IDs for Q1-2011 and Q4-2011.
        3. Fetch the high share-prices for those periods; compare via
           greater_than().
        4. Fetch the dividend figures for those periods; compare likewise.
        5. Combine the two Boolean comparisons with boolean_and().
        6. Translate the result into the required "yes" / "no" string.
    """

    # ------------------------------------------------------------------
    # 1. Company lookup
    # ------------------------------------------------------------------
    company_id = find_company_id_by_symbol("VNO")
    if company_id is None:
        raise RuntimeError("Company symbol 'VNO' not found in the database")

    # ------------------------------------------------------------------
    # 2. Period ID resolution for Q1-2011 and Q4-2011
    # ------------------------------------------------------------------
    period_q1_2011 = get_period_id(company_id, 2011, "1st")
    period_q4_2011 = get_period_id(company_id, 2011, "4th")

    if period_q1_2011 is None or period_q4_2011 is None:
        raise RuntimeError("Could not resolve fiscal periods for VNO FY-2011")

    # ------------------------------------------------------------------
    # 3. Fetch share prices and compare
    # ------------------------------------------------------------------
    high_q1 = fetch_high_price(period_q1_2011)
    high_q4 = fetch_high_price(period_q4_2011)
    price_higher = greater_than(high_q1, high_q4)

    # ------------------------------------------------------------------
    # 4. Fetch dividends and compare
    # ------------------------------------------------------------------
    div_q1 = fetch_dividend(period_q1_2011)
    div_q4 = fetch_dividend(period_q4_2011)
    div_higher = greater_than(div_q1, div_q4)

    # ------------------------------------------------------------------
    # 5. Logical conjunction – both conditions must hold
    # ------------------------------------------------------------------
    both_higher = boolean_and(price_higher, div_higher)

    # ------------------------------------------------------------------
    # 6. Map Boolean to the required answer string
    # ------------------------------------------------------------------
    return "yes" if both_higher else "no"


# ---------------------------------------------------------------------------
# CLI wrapper so the script can be executed in the evaluation harness.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Run the canonical solution using the AUGMENTED toolset.")
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer string will be written.")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
