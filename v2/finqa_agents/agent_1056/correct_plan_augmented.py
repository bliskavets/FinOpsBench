import argparse
from pathlib import Path

# Import augmented toolset (higher-level abstractions only; raw SQL is off-limits)
from tools_augmented import (
    get_asset_id,
    get_useful_life_years,
    compute_yearly_amortization_rate,
    format_rate_as_percentage,
)


###############################################################################
# CORRECT PLAN – AUGMENTED ENVIRONMENT
# ------------------------------------
# We purposely go through several tool calls so that an agent has to chain
# reasoning steps (asset name –> id –> useful life –> rate –> pretty format).
###############################################################################

def main(output_path: str):
    """Derive the yearly amortisation rate for the asset category *trademarks*.

    The logic purposefully mirrors how a human would exploit the exposed
    abstractions:
      1. Look-up the internal *asset_id* for the plain-English name.
      2. Fetch the numerical useful life (in years).
      3. Convert years into a straight-line amortisation rate (decimal).
      4. Format that rate as a percentage string for final reporting.
    """

    # Step 1 – resolve the primary key for the asset we care about.
    trademarks_id = get_asset_id("trademarks")

    # Step 2 – obtain the weighted-average useful life for that asset.
    useful_life_years = get_useful_life_years(trademarks_id)

    # Step 3 – translate years into an annual amortisation rate (decimal).
    yearly_rate_decimal = compute_yearly_amortization_rate(useful_life_years)

    # Step 4 – make it human-readable (percentage with sensible formatting).
    answer = format_rate_as_percentage(yearly_rate_decimal)

    # Persist to the file path supplied by the evaluation harness.
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute yearly amortisation rate for trademarks (augmented DB).")
    parser.add_argument("--output", required=True, help="Destination file for the computed answer.")
    args = parser.parse_args()
    main(args.output)
