import argparse
from typing import Dict
import tools


def compute_domestic_percentage(year: int = 2010) -> str:
    """Compute the percentage (one decimal place) of new sites that are located
    in the United States (labelled as "domestic") for a given year.

    The calculation follows the formula:
        percentage = domestic_count / total_count * 100
    """
    # ------------------------------------------------------------------
    # 1) Gather all site-counts for the requested year in one shot.
    # ------------------------------------------------------------------
    counts_by_geo: Dict[str, int] = tools.get_site_counts_for_year(year)

    if not counts_by_geo:
        raise ValueError(f"No site data available for year {year}.")

    # ------------------------------------------------------------------
    # 2) Extract domestic count and compute total count.
    #    We purposefully do *not* hard-code the other geographies so that the
    #    solution scales if additional geographies are added later on.
    # ------------------------------------------------------------------
    try:
        domestic_count = counts_by_geo["domestic"]
    except KeyError:
        raise KeyError("Domestic count not found in the data for the given year.")

    total_count = sum(counts_by_geo.values())

    # ------------------------------------------------------------------
    # 3) Percentage calculation (rounded to 1 decimal place).
    # ------------------------------------------------------------------
    percentage = (domestic_count / total_count) * 100
    return f"{percentage:.1f}%"


def main(output_path: str):
    answer = compute_domestic_percentage(year=2010)

    # Persist the answer so that the evaluation script can pick it up.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan that utilises tools to compute the answer.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)