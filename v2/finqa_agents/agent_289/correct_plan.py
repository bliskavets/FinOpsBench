import argparse

# Import the abstractions (tools) that wrap access to the synthetic database
from tools import (
    get_basel_i_tier1_common_capital,
    get_estimated_basel_iii_transitional_tier1_common_capital,
)

def solve(year: int = 2013) -> str:
    """Compute whether Basel I Tier 1 common capital is greater than estimated
    Basel III transitional Tier 1 common capital (with 2014 phase-ins) for the
    specified year.

    Parameters
    ----------
    year : int, default 2013
        Reporting year of interest.

    Returns
    -------
    str
        "yes" if Basel I value > Basel III value, otherwise "no".
    """
    basel_i_val = get_basel_i_tier1_common_capital(year)
    basel_iii_val = get_estimated_basel_iii_transitional_tier1_common_capital(year)

    return "yes" if basel_i_val > basel_iii_val else "no"


def main():
    parser = argparse.ArgumentParser(description="Compute the answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to write the plain-text answer")
    args = parser.parse_args()

    answer = solve(year=2013)

    # Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()