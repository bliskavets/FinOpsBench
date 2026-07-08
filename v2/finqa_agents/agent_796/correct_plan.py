import argparse

from tools import list_repurchase_periods, get_repurchase_stats


def compute_treasury_stock_increase_for_q4_2016() -> float:
    """Return the increase in treasury stock (in millions USD) caused by the
    repurchases executed in October–December 2016.
    The calculation follows the wording of the question: treasury stock is
    increased (debited) by the *cost* of the shares that were repurchased.
    """
    # 1. Gather the three repurchase periods that fall in calendar year 2016.
    #    The database has an entry per month; the helper returns them in the
    #    insertion order, which already matches chronological order for this
    #    dataset.
    periods_2016 = list_repurchase_periods(2016)

    # 2. For each period, retrieve the number of shares repurchased and the
    #    average price paid.
    total_cost = 0.0  # in USD
    for period in periods_2016:
        shares, avg_price = get_repurchase_stats(period)
        total_cost += shares * avg_price

    # 3. Convert dollars to millions of dollars.
    total_cost_millions = total_cost / 1_000_000

    # 4. The company normally reports rounded to one decimal place.
    return round(total_cost_millions, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    answer = compute_treasury_stock_increase_for_q4_2016()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()