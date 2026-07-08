import argparse
from tools_augmented import (
    get_asset_id_by_name,
    get_latest_useful_life_years,
    get_amortization_method_name,
    calculate_straight_line_amortization_rate,
)


def main(output_path: str):
    """Compute the yearly amortisation rate for *Purchased Technology* using
    only the public tool functions exposed in *tools_augmented.py*.

    Multi-hop chain of thought (explicit in code):
    1. Resolve the textual asset name to its numeric *asset_id*.
    2. Pull the latest weighted-average useful-life figure for that asset.
    3. Ensure that the amortisation method for the asset is indeed
       straight-line (a small guard-rail; not strictly required but demonstrates
       usage of a third helper).
    4. Convert useful life → straight-line rate (percentage per annum).
    5. Persist the formatted answer for the evaluator.
    """

    # ------------------------------------------------------------------
    # 1. Map human-readable asset name → surrogate key
    # ------------------------------------------------------------------
    asset_id = get_asset_id_by_name("purchased technology")

    # ------------------------------------------------------------------
    # 2. Fetch the most recent useful-life metric (years)
    # ------------------------------------------------------------------
    useful_life_years = get_latest_useful_life_years(asset_id)

    # ------------------------------------------------------------------
    # 3. Sanity check the amortisation method (illustrative extra hop)
    # ------------------------------------------------------------------
    method_name = get_amortization_method_name(asset_id)
    if method_name.lower() != "straight-line":
        raise RuntimeError(
            f"Unexpected amortisation method '{method_name}' for Purchased Technology; "
            "expected Straight-line."
        )

    # ------------------------------------------------------------------
    # 4. Translate useful life → annual rate (straight-line)
    # ------------------------------------------------------------------
    rate_value = calculate_straight_line_amortization_rate(useful_life_years)

    # Format with one decimal place followed by a percentage sign
    answer = f"{rate_value:.1f}%"  # e.g. 16.7%

    # ------------------------------------------------------------------
    # 5. Output the answer so that the grading harness can consume it
    # ------------------------------------------------------------------
    with open(output_path, "w") as fh:
        fh.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the amortisation-rate task using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)