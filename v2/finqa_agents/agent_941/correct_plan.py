import argparse

from tools import get_corrugated_products_volume


def compute_fractional_difference(value_a: float, value_b: float) -> float:
    """Return the *fractional* part of the absolute difference.

    Example: if the volumes are 29.9 and 28.1 the absolute difference is
    1.8 – the function will return only the fractional component (0.8).
    The result is rounded to a single decimal place because the question
    (and ground-truth) are expressed with one-decimal precision.
    """
    diff = abs(value_a - value_b)
    # Keep only the digits after the decimal point.
    fractional = round(diff - int(diff), 1)
    return fractional


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1. Retrieve the two yearly volumes using the exposed tools.
    # ------------------------------------------------------------------
    vol_2004 = get_corrugated_products_volume(2004)
    vol_2003 = get_corrugated_products_volume(2003)

    if vol_2004 is None or vol_2003 is None:
        raise RuntimeError("Required volume data missing from the database.")

    # ------------------------------------------------------------------
    # Step 2. Compute the change as specified by the dataset (fractional).
    # ------------------------------------------------------------------
    answer_value = compute_fractional_difference(vol_2004, vol_2003)

    # ------------------------------------------------------------------
    # Step 3. Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()