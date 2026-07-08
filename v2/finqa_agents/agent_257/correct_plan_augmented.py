import argparse
from pathlib import Path

# Import granular helper functions from the augmented toolset
from tools_augmented import (
    lookup_segment_id,
    lookup_year_id,
    lookup_metric_type_id,
    get_metric_amount,
    sum_metric_amounts,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the benchmark answer using the *augmented* toolset."
    )
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve reference-table IDs (multi-hop preparation)
    # ------------------------------------------------------------------
    year_id = lookup_year_id(2008)          # hop: year → years.id
    da_id = lookup_metric_type_id("DA")    # hop: metric code → metric_types.id

    # Segment names involved in the computation
    americas_seg  = "americas"
    europe_seg    = "europe"
    asia_seg      = "asia pacific"

    americas_id = lookup_segment_id(americas_seg)      # hop: name → segments.id
    europe_id   = lookup_segment_id(europe_seg)
    asia_id     = lookup_segment_id(asia_seg)

    # ------------------------------------------------------------------
    # 2) Fetch *Depreciation & Amortisation* amounts (in millions USD)
    # ------------------------------------------------------------------
    americas_da = get_metric_amount(americas_id, year_id, da_id)

    # For Europe + Asia Pacific we deliberately use the aggregation helper to
    # introduce an additional reasoning step compared with fetching each amount
    # individually.
    europe_asia_total = sum_metric_amounts([europe_id, asia_id], year_id, da_id)

    # ------------------------------------------------------------------
    # 3) Compute the desired percentage and format the answer
    # ------------------------------------------------------------------
    percentage = americas_da / europe_asia_total * 100.0
    answer = f"{percentage:.2f}%"

    # ------------------------------------------------------------------
    # 4) Persist the result so the evaluation harness can read it
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    with output_path.open("w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
