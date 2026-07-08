import argparse
from tools import list_share_classes, get_annual_dividend, calculate_quarterly_dividend

COMPANY_NAME = "Celanese"


def pick_target_share_class(share_classes):
    """Select the Celanese common stock share class that the question is about.

    The scenario describes *Series A Common Stock*.  We therefore pick the first
    share class whose name simultaneously contains the words "series", "a" and
    "common" (case-insensitive).  If such a class cannot be found we raise.
    """
    for cls in share_classes:
        name_low = cls.lower()
        if "series" in name_low and "a" in name_low and "common" in name_low:
            return cls
    raise ValueError("Could not locate Series A Common Stock in share class list.")


def compute_quarterly_dividend():
    # 1. Discover all share classes for Celanese
    share_classes = list_share_classes(COMPANY_NAME)

    # 2. Identify the specific common stock class of interest
    target_class = pick_target_share_class(share_classes)

    # 3. Retrieve the anticipated *annual* dividend (in millions)
    annual_millions = get_annual_dividend(COMPANY_NAME, target_class)

    # 4. Convert to a *quarterly* figure
    quarterly_millions = calculate_quarterly_dividend(annual_millions)

    return quarterly_millions


def main():
    parser = argparse.ArgumentParser(description="Correct plan that uses tools to compute Celanese quarterly dividend (in millions).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    result = compute_quarterly_dividend()

    # Format exactly as required: no trailing zeros/periods if integer, else raw string
    if result % 1 == 0:
        answer_str = f"{int(result)}"
    else:
        # keep maximum of 4 decimal places but avoid scientific notation
        answer_str = ("{:.10f}".format(result)).rstrip("0").rstrip(".")

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()