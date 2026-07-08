import argparse
from tools_augmented import (
    list_counterparties,
    list_instrument_types,
    get_cash_collateral_received_millions,
    get_securities_collateral_received_billions,
    millions_to_billions,
    billions_to_dollars,
)


def compute_total_collateral_usd(report_date: str) -> int:
    """Compute *total* collateral (cash + liquid-securities) for `report_date`.

    The augmented database stores the figures split across counterparties and
    instrument types.  This routine walks through those dimension tables, sums
    the *received* amounts, performs the appropriate unit conversions and
    ultimately returns the total as an *integer* number of U.S. dollars.
    """

    # ------------------------------------------------------------------
    # 1) Aggregate CASH collateral (stored in *millions* of USD)         
    # ------------------------------------------------------------------
    total_cash_bn = 0.0  # running total in **billions** of USD
    for counterparty in list_counterparties():
        try:
            amount_mn = get_cash_collateral_received_millions(report_date, counterparty)
        except ValueError:
            # No *received* cash collateral for this counterparty/date – skip
            continue
        total_cash_bn += millions_to_billions(amount_mn)

    # ------------------------------------------------------------------
    # 2) Aggregate LIQUID-SECURITIES collateral (already in *billions*) 
    # ------------------------------------------------------------------
    total_securities_bn = 0.0
    for instr_desc in list_instrument_types():
        try:
            amount_bn = get_securities_collateral_received_billions(report_date, instr_desc)
        except ValueError:
            # No *received* securities collateral for this instrument/date – skip
            continue
        total_securities_bn += amount_bn

    # ------------------------------------------------------------------
    # 3) Convert grand-total (bn → whole USD)                            
    # ------------------------------------------------------------------
    grand_total_bn = total_cash_bn + total_securities_bn
    return billions_to_dollars(grand_total_bn)


def main():
    parser = argparse.ArgumentParser(
        description="Compute total collateral (all types) using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer_int = compute_total_collateral_usd("2009-12-31")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
