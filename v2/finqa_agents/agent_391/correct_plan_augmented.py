import argparse
from typing import Optional

# Augmented tools layer (richer, normalized schema)
from tools_augmented import (
    list_discontinued_segments,
    get_available_years_for_segment,
    get_net_sales,
    get_income_from_operations,
)


# ---------------------------------------------------------------------------
# Domain-specific helper
# ---------------------------------------------------------------------------

def _pick_glass_segment() -> Optional[str]:
    """Heuristically pick the discontinued *glass* segment.

    The database may contain multiple discontinued segments; the one relevant
    to the SEC filing is the one whose name contains the token "glass".
    """
    for seg in list_discontinued_segments():
        if "glass" in seg.lower():
            return seg
    return None  # Not found – unexpected schema


def compute_operating_income_return_on_sales(year: int = 2016) -> Optional[str]:
    """Compute Operating Income Return on Sales for the glass segment.

    The metric is defined as:
        (Income from operations) / (Net sales) * 100
    expressed as a percentage rounded to one decimal place.
    """
    # 1) Identify the correct discontinued glass segment
    segment_name = _pick_glass_segment()
    if segment_name is None:
        return None  # cannot proceed

    # 2) Make sure data for the desired year exists
    if year not in get_available_years_for_segment(segment_name):
        return None

    # 3) Retrieve the two accounting figures
    net_sales = get_net_sales(segment_name, year)
    income_ops = get_income_from_operations(segment_name, year)

    if net_sales is None or income_ops is None or net_sales == 0:
        return None

    # 4) Calculate and format
    ros = round((income_ops / net_sales) * 100.0, 1)
    return f"{ros}%"


# ---------------------------------------------------------------------------
# CLI entry-point (used by the evaluation harness)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute operating income return on sales for the discontinued glass segment in 2016 using the augmented tools set.")
    parser.add_argument("--output", required=True, help="File path to write the answer string.")
    args = parser.parse_args()

    answer = compute_operating_income_return_on_sales(2016)

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer if answer is not None else "N/A")


if __name__ == "__main__":
    main()
