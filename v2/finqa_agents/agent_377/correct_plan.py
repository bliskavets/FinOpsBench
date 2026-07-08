import argparse
from typing import List

# Import the public tools exposed in step-3
from tools import list_years_with_intrinsic_values, get_intrinsic_value_bln


def compute_total_intrinsic_value(years: List[int]) -> float:
    """Sum the intrinsic values (in **billions**) for the supplied *years*."""
    total = 0.0
    for yr in years:
        total += get_intrinsic_value_bln(yr)
    return total


def format_as_10k_style(value: float) -> str:
    """Return the number using the same style that appears in the 10-K excerpt
    (e.g., 0.4 ➔ ".4").  We keep a sensible precision, but drop any leading
    zero for values between –1 and 1.
    """
    txt = f"{value:.10g}"
    return txt[1:] if txt.startswith("0") else txt


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that derives the answer using the provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # 1️⃣  Discover which years have relevant intrinsic values.
    years = list_years_with_intrinsic_values()

    # 2️⃣  Sum those values (they are already expressed in *billions*).
    total_bln = compute_total_intrinsic_value(years)

    # 3️⃣  Format as required by the question (no leading zero).
    answer = format_as_10k_style(total_bln)

    # 4️⃣  Persist the answer.
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
