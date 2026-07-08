import argparse
from tools import (
    list_entities,
    get_available_years,
    compare_entities_by_year,
)


# -----------------------------------------------------------------------------
# Correct plan logic (narrative):
# 1. Discover which entities are available in the database.
# 2. From that list, find the exact strings that correspond to
#    (a) JPMorgan Chase & Co. common stock, and (b) the S&P 500 Index.
# 3. For JPMorgan, obtain all years that have cumulative-return data and keep
#    the latest year on record.  (The data generator is guaranteed to have the
#    same year coverage for the index, but we do not assume that here.)
# 4. Use the helper `compare_entities_by_year()` to compare the cumulative
#    total return of JPMorgan against the S&P 500 for the selected year.
# 5. Translate the comparison result ("greater", "equal", "less") into the
#    required yes/no answer string.
# -----------------------------------------------------------------------------

def determine_entities() -> tuple[str, str]:
    """Return the canonical names for JPMorgan and the S&P 500 index."""
    entities = list_entities()
    # We allow for substring matching to be resilient to minor wording changes.
    jpm = next(e for e in entities if "jpmorgan" in e.lower())
    sp500 = next(e for e in entities if "s&p 500" in e.lower())
    return jpm, sp500


def decide_year(jpm_entity: str) -> int:
    """Pick the most recent year available for JPMorgan cumulative returns."""
    years = get_available_years(jpm_entity)
    if not years:
        raise ValueError("No year data found for JPMorgan entity; cannot proceed.")
    return max(years)


def did_jpm_outperform() -> str:
    """Return 'yes' if JPMorgan outperformed the S&P 500 index, else 'no'."""
    jpm_entity, sp500_entity = determine_entities()
    year = decide_year(jpm_entity)
    comparison = compare_entities_by_year(jpm_entity, sp500_entity, year)
    return "yes" if comparison == "greater" else "no"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = did_jpm_outperform()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
