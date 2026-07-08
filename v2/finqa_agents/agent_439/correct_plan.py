import argparse
from pathlib import Path

# Import the public tools the agent will eventually have access to
from tools import (
    list_rating_categories,
    get_exposure_net_all_collateral,
    compute_ratio,
)

# ---------------------------------------------------------------------------
# Helper – Encapsulates the exact logic a capable agent is expected to follow
# ---------------------------------------------------------------------------

def solve(year: int = 2016) -> float:
    """Return the ratio for AAA/AAA–AA-/AA3 versus A+/A1–A-/A3 for a given year."""

    # 1. Discover all rating buckets that exist for the requested year.
    available_categories = list_rating_categories(year)

    # 2. Locate the exact, case-insensitive match strings we care about.
    #    We do it this way so the procedure does not rely on hard-coding the
    #    insertion order of the database.
    target_aaa = next(
        (cat for cat in available_categories if "aaa" in cat.lower() and "aa-" in cat.lower()),
        None,
    )
    target_a = next(
        (cat for cat in available_categories if cat.lower().startswith("a+/a1")),
        None,
    )

    if target_aaa is None or target_a is None:
        raise RuntimeError("Required rating categories not present in the DB.")

    # 3. Fetch the exposures (net of all collateral) for both categories.
    aaa_exposure = get_exposure_net_all_collateral(target_aaa, year)
    a_exposure = get_exposure_net_all_collateral(target_a, year)

    if aaa_exposure is None or a_exposure is None:
        raise RuntimeError("Exposure data missing for one of the categories.")

    # 4. Compute the desired ratio using the provided arithmetic helper.
    return compute_ratio(aaa_exposure, a_exposure, precision=2)


# ---------------------------------------------------------------------------
# CLI entry-point – mirrors the specification used throughout the repository
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the required exposure ratio for JPMorgan synthetic data.")
    parser.add_argument("--output", required=True, help="File where the answer will be stored as plain text.")
    args = parser.parse_args()

    ratio = solve(year=2016)

    # Ensure the directory exists before writing (useful for automated runners)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()