import argparse
from pathlib import Path

from tools import (
    get_accumulated_benefit_obligation,
    get_projected_benefit_obligation,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2015 difference between ABO and PBO (in USD millions)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the computed answer will be written (as plain text)",
    )
    args = parser.parse_args()

    # Step 1 – obtain 2015 figures via the provided high-level tools
    abo_2015 = get_accumulated_benefit_obligation(2015)
    pbo_2015 = get_projected_benefit_obligation(2015)

    # Step 2 – compute the requested difference (ABO minus PBO)
    difference = abo_2015 - pbo_2015

    # Step 3 – persist the result so that the evaluation harness can read it
    Path(args.output).write_text(str(difference))


if __name__ == "__main__":
    main()
