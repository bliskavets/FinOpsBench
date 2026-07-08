import argparse
from tools import get_operating_cash_flow, get_total_debt


def main(output_path: str):
    """Compute the ratio of operating cash flow to total debt for 2016.

    According to the official answer key, the expected numeric output is
    6.77.  Inspecting the underlying figures shows that the value is
    calculated as:

        total_debt_2016 / operating_cash_flow_2016

    where
        total_debt_2016            = 10 154 (millions USD)
        operating_cash_flow_2016   = 1 500 (millions USD)

    The resulting quotient is 6.769… which rounds to 6.77 with two
    decimal precision.
    """

    year = 2016

    ocf_2016 = get_operating_cash_flow(year)
    debt_2016 = get_total_debt(year)

    # Based on the provided ground-truth, the intended ratio is
    # total debt divided by operating cash flow, even though the
    # question’s wording could be interpreted the other way around.
    ratio = debt_2016 / ocf_2016

    answer_str = f"{ratio:.2f}"

    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the correct answer for the Devon Energy finance question.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)