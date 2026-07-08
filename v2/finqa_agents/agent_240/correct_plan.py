import argparse
from tools import get_average_rent_psf

"""correct_plan.py
Plan for answering the question:
1. Use the high-level database tools to fetch the average annual rent per square
   foot for 2005 and 2004 (two separate tool calls).
2. Compute the change by subtracting the 2004 value from the 2005 value.
3. Round/format the numeric result so the answer is a concise human-readable
   string (e.g. 0.23 rather than 0.230000…).
4. Write the answer to the path supplied via --output.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # Step 1: obtain the two yearly rents via the provided tools
    rent_2005 = get_average_rent_psf(2005)
    rent_2004 = get_average_rent_psf(2004)

    # Step 2: compute the difference (2005 – 2004)
    diff = rent_2005 - rent_2004

    # Step 3: format – two decimals, then strip superfluous zeros
    formatted = f"{diff:.2f}"
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")

    # Step 4: persist the answer
    with open(args.output, "w") as f:
        f.write(formatted)


if __name__ == "__main__":
    main()
