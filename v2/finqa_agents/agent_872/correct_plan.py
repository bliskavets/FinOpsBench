import argparse
from tools import get_reported_net_revenue, get_revenue_component_amount


def compute_adjusted_net_revenue(year: int = 2016) -> int:
    """Return the net revenue for *year* after removing the FitzPatrick reimbursement gain.

    Parameters
    ----------
    year : int
        Fiscal year to analyse (defaults to 2016, the year referenced in the
        question).
    """
    # 1. Obtain the reported figure directly from the database via helper tool
    reported = get_reported_net_revenue(year)
    if reported is None:
        raise ValueError(f"No reported net revenue found for year {year}.")

    # 2. Fetch the amount attributable to the FitzPatrick reimbursement gain
    fitz_gain = get_revenue_component_amount(year, "fitzpatrick reimbursement")
    if fitz_gain is None:
        raise ValueError("Could not locate FitzPatrick reimbursement component.")

    # 3. Remove the gain to obtain the hypothetical net revenue
    return reported - fitz_gain


def main():
    parser = argparse.ArgumentParser(description="Compute adjusted 2016 net revenue.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    adjusted_value = compute_adjusted_net_revenue()

    with open(args.output, "w") as f:
        f.write(str(adjusted_value))


if __name__ == "__main__":
    main()
