import argparse

from tools_augmented import (
    list_securitization_quarters,
    get_quarterly_securitization_amount,
    get_gaap_cash_from_operations,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    target_year = 2010

    # ------------------------------------------------------------------
    # Step-1: figure out which quarters have securitization data
    # ------------------------------------------------------------------
    quarters = list_securitization_quarters(target_year)

    # ------------------------------------------------------------------
    # Step-2: aggregate the quarterly amounts → yearly total (one hop)
    # ------------------------------------------------------------------
    total_securitization = 0.0
    for q in quarters:
        amt = get_quarterly_securitization_amount(target_year, q)
        total_securitization += amt

    # ------------------------------------------------------------------
    # Step-3: obtain GAAP cash-from-operations (second hop)
    # ------------------------------------------------------------------
    gaap_cash_ops = get_gaap_cash_from_operations(target_year)

    # ------------------------------------------------------------------
    # Step-4: derive the adjusted operating cash (GAAP + securitization)
    # ------------------------------------------------------------------
    adjusted_cash_ops = gaap_cash_ops + total_securitization

    # ------------------------------------------------------------------
    # Step-5: compute the required percentage (third hop / final calc)
    # ------------------------------------------------------------------
    pct = compute_percentage(part=total_securitization, whole=adjusted_cash_ops, decimals=1)
    answer = f"{pct}%"

    # ------------------------------------------------------------------
    # Persist answer for automated evaluation
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
