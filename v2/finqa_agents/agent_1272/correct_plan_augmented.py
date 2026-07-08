import argparse
from tools_augmented import (
    list_satellites_by_operator,
    get_yearly_minimum_payment,
    get_operator_total_minimum_payments,
)


def compute_percentage(part: float, whole: float) -> str:
    """Return whole-number percentage string such as "11%".

    Rounds using built-in round() which follows bankers-rounding rules; all
    values involved are far from .5 so the behaviour is deterministic.
    """
    if whole == 0:
        raise ZeroDivisionError("Denominator is zero; cannot compute percentage.")
    pct = round((part / whole) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser("Compute % of Dish Network future minimum lease payments due in 2019")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover Dish-operated satellites via the dedicated tool
    # ------------------------------------------------------------------
    dish_sats = list_satellites_by_operator("Dish Network Corporation")
    if not dish_sats:
        raise RuntimeError("No satellites found for Dish Network Corporation – DB corrupted?")

    # ------------------------------------------------------------------
    # Step 2: Gather 2019 minimum payment for each satellite and sum
    # ------------------------------------------------------------------
    amount_2019_total = 0.0
    for sat in dish_sats:
        sat_id = sat["id"]
        amount_2019_total += get_yearly_minimum_payment(sat_id, "2019")

    # ------------------------------------------------------------------
    # Step 3: Get disclosed grand total of future minimum lease payments
    # ------------------------------------------------------------------
    total_future_min = get_operator_total_minimum_payments("Dish Network Corporation")

    # ------------------------------------------------------------------
    # Step 4: Compute percentage
    # ------------------------------------------------------------------
    answer = compute_percentage(amount_2019_total, total_future_min)

    # ------------------------------------------------------------------
    # Step 5: Persist answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
