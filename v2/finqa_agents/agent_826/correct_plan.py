import argparse
from tools import get_beginning_balance, get_total_adjustments, compute_percentage


def main(output_path: str):
    """Derive the requested portion (percentage) using the provided tool layer."""
    beginning_balance = get_beginning_balance()
    adjustments = get_total_adjustments()

    # Portion of the beginning balance represented by the adjustments
    pct = compute_percentage(adjustments, beginning_balance, decimal_places=1)

    answer = f"{pct}%"

    with open(output_path, "w") as f:
        f.write(answer)


def cli():
    parser = argparse.ArgumentParser(description="Compute the portion of beginning balance regulated through adjustments.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)


if __name__ == "__main__":
    cli()
