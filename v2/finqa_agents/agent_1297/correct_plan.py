import argparse
from tools import (
    get_chicago_2008_spread,
    get_gulf_coast_2008_spread,
    compute_difference,
)


def main(output_path: str):
    """Use the available tools to compute the requested difference and
    write the formatted answer to *output_path*."""
    # 1. Obtain individual crack spreads via provided abstractions.
    chicago_spread = get_chicago_2008_spread()
    gulf_spread = get_gulf_coast_2008_spread()

    # 2. Compute the arithmetic difference (Chicago − Gulf Coast).
    difference = compute_difference(chicago_spread, gulf_spread)

    # 3. Format the result exactly as required (e.g., "$ 0.82").
    answer = f"$ {difference:.2f}"

    # 4. Persist the answer so the evaluation framework can read it.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the crack-spread difference for 2008.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
