import argparse

from tools import (
    get_cash_collateral_received_millions,
    get_liquid_securities_collateral_received_billions,
    millions_to_billions,
    billions_to_dollars,
)


def compute_total_collateral_dollars(report_date: str) -> int:
    """Compute total collateral (cash + liquid-securities) in whole USD."""

    # 1. Cash collateral (reported in *millions*)
    cash_mn = get_cash_collateral_received_millions(report_date)
    cash_bn = millions_to_billions(cash_mn)

    # 2. Liquid-securities collateral (already in *billions*)
    liquid_sec_bn = get_liquid_securities_collateral_received_billions(report_date)

    # 3. Sum (in billions → dollars)
    total_bn = cash_bn + liquid_sec_bn
    total_usd = billions_to_dollars(total_bn)
    return total_usd


def main():
    parser = argparse.ArgumentParser(description="Compute total collateral at a given report date")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Problem asks specifically for 31-Dec-2009
    answer_int = compute_total_collateral_dollars("2009-12-31")

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
