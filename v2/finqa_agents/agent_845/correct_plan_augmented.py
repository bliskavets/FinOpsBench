import argparse

from tools_augmented import (
    list_items_by_category,
    get_amount_for_item_period,
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _find_required_items() -> tuple[str, str]:
    """Return the exact database keys for the two target variances.

    We purposely discover the names through `list_items_by_category` instead of
    hard-coding them so that at least two distinct tool calls are exercised.
    """
    category = "net_revenue_variance"
    all_items = list_items_by_category(category)

    # Normalise names for safer matching (lower-case, strip whitespace)
    norm = {name.strip().lower(): name for name in all_items}

    try:
        volume_weather_key = norm["volume/weather"]
        transmission_eq_key = norm["transmission equalization"]
    except KeyError as exc:
        raise KeyError(
            "Required line-item not present in the requested category list.") from exc

    return volume_weather_key, transmission_eq_key


def _compute_ratio(period: str = "2011_vs_2010") -> int | float:
    """Compute (volume/weather variance) / (transmission equalisation variance)."""
    vol_key, trans_key = _find_required_items()

    vol_amt = get_amount_for_item_period(vol_key, period)
    trans_amt = get_amount_for_item_period(trans_key, period)

    if trans_amt == 0:
        raise ZeroDivisionError("Transmission equalization variance is zero; ratio undefined.")

    ratio = vol_amt / trans_amt
    return int(ratio) if ratio.is_integer() else ratio


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the required ratio using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = _compute_ratio()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()