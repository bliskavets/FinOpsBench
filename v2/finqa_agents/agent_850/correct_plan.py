import argparse
from tools import get_regulation_impact_by_year, sum_millions


def main():
    """Compute the combined Dodd-Frank negative revenue impact for 2011 and 2012."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch individual impacts (magnitudes, in millions) year by year
    # ------------------------------------------------------------------
    impact_2011 = get_regulation_impact_by_year("Dodd-Frank", 2011)
    impact_2012 = get_regulation_impact_by_year("Dodd-Frank", 2012)

    # ------------------------------------------------------------------
    # 2. Combine them using the arithmetic helper
    # ------------------------------------------------------------------
    total_impact = int(sum_millions([impact_2011, impact_2012]))

    # ------------------------------------------------------------------
    # 3. Persist the answer exactly as a string
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(total_impact))


if __name__ == "__main__":
    main()
