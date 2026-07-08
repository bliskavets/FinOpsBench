import argparse
from tools import list_dilutive_effects, compute_average, truncate_to_two_decimals


def format_answer(value: float) -> str:
    """Format the float so that trailing zeros (and the dot) are removed if not needed."""
    as_str = f"{value:.2f}"
    if "." in as_str:
        as_str = as_str.rstrip("0").rstrip(".")
    return as_str


def main() -> str:
    # Step 1: gather raw data for the required years (2012‒2014 inclusive)
    effects = list_dilutive_effects(2012, 2014)

    # Step 2: compute arithmetic mean
    avg = compute_average(effects)

    # Step 3: truncate (not round) to two decimals, per disclosure conventions
    truncated = truncate_to_two_decimals(avg)

    # Step 4: turn into human-readable string
    return format_answer(truncated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f:
        f.write(answer)
