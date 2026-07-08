import argparse
from tools import get_requested_retail_rate_increase, get_net_revenue_increase


def compute_ratio(company: str, year: int) -> float:
    """Compute the ratio of requested retail rate increase to net revenue increase.

    Parameters
    ----------
    company : str
        Company name.
    year : int
        Filing year.

    Returns
    -------
    float
        Rounded ratio to two decimal places.
    """
    requested = get_requested_retail_rate_increase(company, year)
    net_inc = get_net_revenue_increase(company, year)

    if requested is None or net_inc is None:
        raise ValueError("Required data not found in the database.")
    if net_inc == 0:
        raise ZeroDivisionError("Net increase in revenue is zero; cannot divide.")

    return round(requested / net_inc, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # The scenario is about Entergy Arkansas's 2016 filing
    answer = compute_ratio("Entergy Arkansas", 2016)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()