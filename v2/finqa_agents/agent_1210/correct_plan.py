import argparse
from tools import (
    list_all_periods,
    get_rent_obligations_by_period,
    get_sublease_income_by_period,
)


def compute_portion_of_obligations_covered() -> str:
    """Return the % of total rent obligations that will be offset by sublease income."""
    periods = list_all_periods()

    total_obligations = 0.0
    total_sublease_income = 0.0

    for p in periods:
        obligations = get_rent_obligations_by_period(p)
        sublease_inc = get_sublease_income_by_period(p)
        total_obligations += obligations
        # take absolute value: income stored as negative (cash inflow) in DB
        total_sublease_income += abs(sublease_inc)

    if total_obligations == 0:
        raise ValueError("Total rent obligations are zero; cannot compute portion.")

    portion = (total_sublease_income / total_obligations) * 100
    portion_rounded = round(portion, 1)
    return f"{portion_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute what portion of total rent obligations will be paid-off through sublease rental income.")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_portion_of_obligations_covered()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()