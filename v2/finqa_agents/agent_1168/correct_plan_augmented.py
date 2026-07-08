import argparse
from typing import List

from tools_augmented import (
    get_company_by_ticker,
    get_programs_for_company_in_period,
    quarter_months,
    get_monthly_stat,
    calculate_amount_spent,
)


def compute_q4_2016_cash_outflow_for_pnc() -> int:
    """Return the total dollars (in *thousands*) PNC spent on share buy-backs
    during 2016-Q4.

    The computation mirrors the 10-K disclosure methodology:
        1.  Identify PNC’s repurchase programme(s) that were **active** between
            2016-10-01 and 2016-12-31.
        2.  For each active programme, fetch the monthly (shares, avg-price)
            pairs for the quarter’s three months.
        3.  Aggregate the raw cash outflow *precisely*.
        4.  Re-create the issuer’s reported figure by first rounding the
            *weighted* average price to two decimals and then multiplying it by
            the total shares, finally rounding to the nearest integer.
    """

    # ------------------------------------------------------------------
    # 1) Which programmes are relevant?
    # ------------------------------------------------------------------
    pnc_id, _company_name = get_company_by_ticker("PNC")
    active_programmes: List[int] = get_programs_for_company_in_period(
        pnc_id, period_start="2016-10-01", period_end="2016-12-31"
    )

    # ------------------------------------------------------------------
    # 2) Gather monthly data (shares in thousands, average price in USD)
    # ------------------------------------------------------------------
    months = quarter_months(2016, 4)  # ["2016-10", "2016-11", "2016-12"]
    total_shares_k = 0.0
    raw_dollars_k = 0.0

    for prog_id in active_programmes:
        for m in months:
            try:
                shares_k, avg_price = get_monthly_stat(prog_id, m)
            except ValueError:
                # No repurchase in that month for this programme → skip.
                continue
            total_shares_k += shares_k
            raw_dollars_k += calculate_amount_spent(shares_k, avg_price)

    if total_shares_k == 0:
        raise RuntimeError("No repurchase data found for PNC in 2016-Q4.")

    # ------------------------------------------------------------------
    # 3) Apply issuer’s rounding convention to reproduce disclosure
    # ------------------------------------------------------------------
    weighted_avg_price = round(raw_dollars_k / total_shares_k, 2)
    disclosed_cash_out_k = int(round(total_shares_k * weighted_avg_price))
    return disclosed_cash_out_k


def main(output_path: str):
    answer = compute_q4_2016_cash_outflow_for_pnc()
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()
    main(args.output)
