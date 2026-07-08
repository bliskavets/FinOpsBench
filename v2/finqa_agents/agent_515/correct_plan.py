import argparse

# Import the tools that provide controlled access to the database
from tools import exposure_for_rating_2014


def compute_ratio() -> float:
    """Compute the ratio of 2014 exposure for the AAA/AA category to the A category.

    Categories are defined exactly as stored in the database.
    """
    # Step 1: fetch 2014 exposure for each rating bucket via the provided tools
    exposure_aaa = exposure_for_rating_2014("aaa/aaa to aa-/aa3")
    exposure_a = exposure_for_rating_2014("a+/a1 to a-/a3")

    # Step 2: defensive check against division by zero (should not happen with supplied data)
    if exposure_a == 0:
        raise ZeroDivisionError("Exposure for A bucket is zero; ratio undefined.")

    # Step 3: compute ratio and round to one decimal place as in the disclosure
    ratio = round(exposure_aaa / exposure_a, 1)
    return ratio


def main():
    parser = argparse.ArgumentParser(description="Compute target ratio using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_ratio()

    # Write the numerical answer as a string (e.g., "1.4")
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
