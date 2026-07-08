import argparse
from typing import List

from tools_augmented import (
    list_companies,
    list_company_segments,
    list_years_for_company_segment,
    list_available_metrics,
    describe_metric,
    get_segment_metric_amount,
)


# ---------------------------------------------------------------------------
# Helper functions                                                           |
# ---------------------------------------------------------------------------

def _pick_company(target_name: str) -> str:
    """Return the canonical company name as stored in the DB that matches
    *target_name* (case–insensitive).  Raises `ValueError` if not found."""
    companies: List[str] = list_companies()            # Hop 1
    for comp in companies:
        if comp.lower() == target_name.lower():
            return comp
    raise ValueError(f"Company '{target_name}' not found. Available: {companies}")


def _pick_segment(company: str, segment_substr: str) -> str:
    """Return the first segment of *company* whose name contains
    *segment_substr* (case–insensitive).  Raises `ValueError` if none match."""
    segments: List[str] = list_company_segments(company)  # Hop 2
    for seg in segments:
        if segment_substr.lower() in seg.lower():
            return seg
    raise ValueError(
        f"No segment matching '{segment_substr}' for company '{company}'. Available: {segments}"
    )


def compute_percentage(company_hint: str, segment_hint: str, year: int,
                       numerator_metric: str, denominator_metric: str) -> str:
    """Compute the ratio `numerator_metric / denominator_metric` (as %)
    for the specified (company, segment, year).  Multiple *tool* calls are
    deliberately used so that the path mirrors what an agent must do.
    """

    # --------------------- Identify the canonical company -----------------
    company = _pick_company(company_hint)

    # --------------------- Identify the relevant segment ------------------
    segment = _pick_segment(company, segment_hint)

    # --------------------- Confirm the year exists for that segment -------
    years_available = list_years_for_company_segment(company, segment)  # Hop 3
    if year not in years_available:
        raise ValueError(
            f"Year {year} not found for (company, segment)=({company}, {segment})."
        )

    # --------------------- Check metric availability ----------------------
    metrics_available = list_available_metrics(company, segment, year)  # Hop 4
    for metric in (numerator_metric, denominator_metric):
        if metric.lower() not in [m.lower() for m in metrics_available]:
            raise ValueError(f"Metric '{metric}' not available for {segment} in {year}.")
        # (Optional) textual description – forces an extra hop
        _ = describe_metric(metric)                                     # Hop 5

    # --------------------- Retrieve the numeric values --------------------
    numerator_val = get_segment_metric_amount(
        company, segment, year, numerator_metric
    )                                                                   # Hop 6a
    denominator_val = get_segment_metric_amount(
        company, segment, year, denominator_metric
    )                                                                   # Hop 6b

    # --------------------- Final computation ------------------------------
    percentage = (numerator_val / denominator_val) * 100.0
    return f"{percentage:.2f}%"  # format with two decimal places


# ---------------------------------------------------------------------------
# CLI wrapper                                                                |
# ---------------------------------------------------------------------------

def main(output_path: str):
    answer = compute_percentage(
        company_hint="Entergy",
        segment_hint="Wholesale Commodities",
        year=2017,
        numerator_metric="nuclear fuel expenses",
        denominator_metric="net revenue",
    )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct augmented plan to compute nuclear fuel expenses as a percentage of 2017 net revenue."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be stored."
    )
    args = parser.parse_args()

    main(args.output)
