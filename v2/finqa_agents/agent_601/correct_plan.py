import argparse
import sys
from pathlib import Path

# Import the public tools created in tools.py
from tools import fetch_non_vested_awards, compute_percentage_change  # type: ignore


def main() -> None:  # noqa: D401
    """Obtain the 2012 and 2013 non-vested award counts via tools and compute % change."""
    parser = argparse.ArgumentParser(description="Correct plan to compute the required percentage change.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # Step 1: Retrieve data for both years using the provided abstraction tool.
    awards_2012 = fetch_non_vested_awards(2012)
    awards_2013 = fetch_non_vested_awards(2013)

    # Step 2: Compute the percentage change using the second tool.
    answer = compute_percentage_change(awards_2012, awards_2013)

    # Step 3: Persist the answer to the designated output file.
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    # Delegate to main so this script can be imported without side-effects.
    main()
