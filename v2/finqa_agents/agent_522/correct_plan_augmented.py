import argparse
from typing import List

from tools_augmented import (
    list_available_regions,
    get_region_id,
    get_consumer_packaging_sales_raw,
    convert_unit_to_millions,
    convert_currency_to_usd,
)


def get_sales_millions_usd(region_name: str, year: int) -> float:
    """Helper that wraps the multi-step pipeline to obtain *millions USD* sales
    for a concrete (region, year) tuple using only the low-level augmented tools.
    """
    r_id = get_region_id(region_name)
    amount, unit, currency = get_consumer_packaging_sales_raw(r_id, year)
    amount_m = convert_unit_to_millions(amount, unit)  # → millions (original currency)
    usd_m = convert_currency_to_usd(amount_m, currency, year)  # → millions USD
    return usd_m


def compute_total_sales(year: int) -> float:
    """Aggregate consumer-packaging sales across *all* regions for the year."""
    total = 0.0
    for region in list_available_regions():
        try:
            total += get_sales_millions_usd(region, year)
        except ValueError:
            # Region has no data for this year – harmless; skip.
            continue
    return total


def percentage(part: float, whole: float) -> int:
    if whole == 0:
        raise ZeroDivisionError("Total sales is zero; cannot compute percentage.")
    return int(round((part / whole) * 100))


def main(output_path: str):
    YEAR = 2011
    REGION = "North America"

    na_sales = get_sales_millions_usd(REGION, YEAR)
    total_sales = compute_total_sales(YEAR)

    pct = percentage(na_sales, total_sales)
    answer = f"{pct}%"

    with open(output_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer using augmented toolset.")
    parser.add_argument("--output", required=True, help="Where to write the final answer text.")
    args = parser.parse_args()

    main(args.output)
