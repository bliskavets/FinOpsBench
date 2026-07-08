import argparse
from tools_augmented import (
    get_company_id_by_name,
    get_metric_id,
    get_financial_data,
)


def compute_outstanding_shares(company_name: str = "Hologic, Inc.", year: int = 2007) -> float:
    """Compute the estimated number of outstanding shares (in thousands).

    The calculation mirrors the financial-statement convention used in the
    original disclosure: monetary line items are reported *in thousands of
    dollars* whereas EPS is expressed in *dollars per share*.  Therefore,
    dividing the two raw values directly yields a share count *in thousands*.
    """

    # ------------------------------------------------------------------
    # 1) Resolve entity & metric identifiers – indirection layer increases
    #    the number of hops required from an agent perspective.
    # ------------------------------------------------------------------
    company_id = get_company_id_by_name(company_name)

    net_income_metric_id = get_metric_id("net_income")
    eps_basic_metric_id = get_metric_id("eps_basic")

    # ------------------------------------------------------------------
    # 2) Pull the data points for the specific year.
    # ------------------------------------------------------------------
    net_income_val, net_income_unit = get_financial_data(
        company_id, year, net_income_metric_id
    )
    eps_val, eps_unit = get_financial_data(company_id, year, eps_basic_metric_id)

    # Sanity checks (defensive programming – not strictly necessary but
    # documents the expected units).
    assert net_income_unit == "thousand_usd", "Unexpected unit for net income"
    assert eps_unit == "usd_per_share", "Unexpected unit for EPS"

    # ------------------------------------------------------------------
    # 3) Compute the outstanding shares.  Because the numerator is expressed
    #    in *thousands* of dollars and the denominator in *dollars/share*, the
    #    division gives a share count *in thousands*.
    # ------------------------------------------------------------------
    shares_thousands = net_income_val / eps_val

    # Round to one decimal place to match the precision of the reference answer.
    return round(shares_thousands, 1)


# ----------------------------------------------------------------------
# Script entry point – writes the answer to a file specified by --output.
# ----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_outstanding_shares()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()