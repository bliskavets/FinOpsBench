import argparse
from tools import get_financial_metric_value


def compute_ratio(value_2002: float, value_2001: float) -> float:
    """Return the ratio 2002 / 2001 rounded to two decimals."""
    if value_2001 == 0:
        raise ZeroDivisionError("Impairment adjustment for 2001 is zero – cannot compute ratio.")
    return round(value_2002 / value_2001, 2)


def main(output_path: str):
    # Retrieve the absolute impairment‐adjustment amounts for both years
    val_2002 = get_financial_metric_value(2002, "impairment_adjustment")
    val_2001 = get_financial_metric_value(2001, "impairment_adjustment")

    ratio = compute_ratio(val_2002, val_2001)

    # Persist the answer as a plain string (e.g., "1.95")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ratio of impairment adjustment (2002 vs 2001).")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
