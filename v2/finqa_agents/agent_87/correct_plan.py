import argparse
from tools import get_net_revenue


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step-1: fetch 2014 figure
    revenue_2014 = get_net_revenue(2014)
    if revenue_2014 is None:
        raise ValueError("Missing 2014 net revenue in database")

    # Step-2: fetch 2015 figure
    revenue_2015 = get_net_revenue(2015)
    if revenue_2015 is None:
        raise ValueError("Missing 2015 net revenue in database")

    # Step-3: compute the year-over-year net change (2015 − 2014)
    net_change = revenue_2015 - revenue_2014  # expected −558 (in millions USD)

    # Output the answer as a plain string
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
