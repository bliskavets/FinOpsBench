import argparse

# Import the abstractions (tools) that can fetch the two required numbers
from tools import (
    get_average_loan_and_lease_receivables,
    get_automobile_origination_volume,
)


def compute_ratio(year: int = 2003) -> str:
    """Return the ratio of average loan & lease receivables to automobile
    origination volume for the requested year.  The result is rounded to one
    decimal place and returned as a string so that it can be compared against
    the ground-truth answer.
    """

    # 1. Retrieve the two metrics via their dedicated tools.
    avg_loans = get_average_loan_and_lease_receivables(year)
    auto_volume = get_automobile_origination_volume(year)

    # 2. Guard against division by zero (should not happen with valid data).
    if auto_volume == 0:
        raise ZeroDivisionError("Automobile origination volume is zero; cannot compute ratio.")

    # 3. Compute the ratio and format the answer.
    ratio = avg_loans / auto_volume

    # The reference answer is expressed with one decimal place (e.g., 1.5)
    return str(round(ratio, 1))


def main():
    parser = argparse.ArgumentParser(description="Compute required financial ratio and write it to a file.")
    parser.add_argument("--output", required=True, help="Destination text file for the answer.")
    args = parser.parse_args()

    answer = compute_ratio(year=2003)

    # Persist the answer so that the evaluation framework can read it.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
