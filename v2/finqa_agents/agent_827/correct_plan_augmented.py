import argparse
from pathlib import Path

# Import the *augmented* tool set
from tools_augmented import (
    list_company_segments,
    get_segment_revenue,
    sum_company_revenue,
    calculate_percentage_change,
    format_percent_round,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Deterministically compute the answer to the benchmark question "
            "(percent increase in Aon's revenue from 2010→2011) using only the "
            "publicly-exposed augmented tools—exactly as an agent must."
        )
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    company = "Aon"

    # ------- Hop 1: discover which segments belong to the target company -------
    segments = list_company_segments(company)
    if not segments:
        raise RuntimeError("No segments returned for company 'Aon'. Database might be corrupted.")

    # ------- Hop 2: obtain and sum revenues for each year across segments -------
    revenue_by_year = {2010: 0.0, 2011: 0.0}
    for yr in revenue_by_year.keys():
        # Either use the dedicated aggregation helper or manual summation.
        # We purposefully *both* exercise the lower-level get_segment_revenue calls
        # (to illustrate a multi-hop route) and cross-check with the helper to
        # guarantee data consistency.

        # Manual accumulation via per-segment tool
        manual_sum = 0.0
        for seg in segments:
            manual_sum += get_segment_revenue(company, seg, yr)

        # Sanity check by comparing against the aggregation helper (optional)
        helper_sum = sum_company_revenue(company, yr)
        assert abs(manual_sum - helper_sum) < 1e-6, "Mismatch between aggregation paths!"

        revenue_by_year[yr] = manual_sum  # we could have used helper_sum as well

    # ------- Hop 3: compute the percentage increase -------
    pct_increase = calculate_percentage_change(revenue_by_year[2011], revenue_by_year[2010])

    # ------- Hop 4: format as whole-number percent string -------
    answer = format_percent_round(pct_increase)

    # Persist result so the evaluation harness can verify it
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
