import argparse
from pathlib import Path

# ----------------------------------------------------------
# Import the high-level tools crafted in **step 6**
# ----------------------------------------------------------
from tools_augmented import (
    search_metrics_by_keyword,
    get_metric_id,
    get_amount_for_metric,
    calculate_percentage,
)


# ----------------------------------------------------------
# Helper utilities                                           
# ----------------------------------------------------------

def _select_exact_metric(keyword: str, expected_substring: str) -> int:
    """Return the *metric_id* of the metric whose name contains
    *keyword* **and** *expected_substring* (both case-insensitive).

    Rationale: *search_metrics_by_keyword* may return several names.  We pick
    the one that carries the identifying substring we anticipate (for
    instance, "as reported" for net earnings).
    """
    candidates = search_metrics_by_keyword(keyword)
    lowered_expected = expected_substring.lower()
    for name in candidates:
        if lowered_expected in name.lower():
            return get_metric_id(name)
    # As a fallback, if no candidate contains the secondary substring, we
    # assume the *first* match is the correct one.
    if not candidates:
        raise ValueError(f"No metric found for keyword='{keyword}'.")
    return get_metric_id(candidates[0])


# ----------------------------------------------------------
# Main computation                                           
# ----------------------------------------------------------

def main() -> None:  # pragma: no cover – entry-point
    parser = argparse.ArgumentParser(
        description="Compute 2019 percentage of net earnings to operating cash flow using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    out_path = Path(args.output)

    fiscal_year = 2019

    # 1️⃣  Identify and fetch *net earnings* amount
    net_earnings_id = _select_exact_metric(
        keyword="net earnings",
        expected_substring="as reported",
    )
    net_earnings_amt = get_amount_for_metric(net_earnings_id, fiscal_year)

    # 2️⃣  Identify and fetch *operating cash flow* amount
    cash_flow_id = _select_exact_metric(
        keyword="net cash provided by operating activities",
        expected_substring="operating activities",
    )
    cash_flow_amt = get_amount_for_metric(cash_flow_id, fiscal_year)

    # 3️⃣  Compute the requested percentage (one decimal place)
    answer = calculate_percentage(net_earnings_amt, cash_flow_amt, rounding=1)

    # 4️⃣  Persist
    out_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()