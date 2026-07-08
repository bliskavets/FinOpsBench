import argparse
from tools import get_net_revenue, get_retail_electric_price_variance


def compute_portion() -> str:
    """Compute what portion of the *net change* in net revenue (2010 vs 2009)
    is attributable to the retail-electric-price variance.

    Returns
    -------
    str
        Percentage formatted with a single decimal place and a trailing % sign.
    """
    rev_2009 = get_net_revenue(2009)
    rev_2010 = get_net_revenue(2010)
    retail_variance = get_retail_electric_price_variance()

    net_change = rev_2010 - rev_2009
    if net_change == 0:
        raise ZeroDivisionError("Net change in revenue is zero – cannot compute portion.")

    portion_pct = retail_variance / net_change * 100.0
    return f"{portion_pct:.1f}%"


def main():
    return compute_portion()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the correct plan and write the answer to a file.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    answer = main()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)
