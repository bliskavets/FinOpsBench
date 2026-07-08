import argparse
import math
from tools import get_total_capacity_acquired_2010, get_project_capacity


def compute_percentage(numerator: int, denominator: int) -> int:
    """Return rounded percentage (whole number) of numerator/denominator*100."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero when computing percentage")
    pct = numerator / denominator * 100
    return round(pct)


def main():
    parser = argparse.ArgumentParser(description="Compute share of MW attributable to Nueva Ventanas in 2010 acquisitions/operations.")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written")
    args = parser.parse_args()

    total_mw = get_total_capacity_acquired_2010()
    nueva_ventanas_mw = get_project_capacity("nueva ventanas")

    answer_pct = compute_percentage(nueva_ventanas_mw, total_mw)
    answer_str = f"{answer_pct}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()