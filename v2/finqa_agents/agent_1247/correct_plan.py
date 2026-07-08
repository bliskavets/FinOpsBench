import argparse
from tools import (
    get_extensions_and_discoveries_total,
    get_proved_undeveloped_reserves_total,
)

def compute_percentage() -> str:
    """Compute the requested percentage using the abstraction tools.

    Formula (all values in mmboe):
        (Extensions & Discoveries 2014 + PUD 2013) / PUD 2014 * 100
    """
    # Gather the necessary data via the provided domain-specific tools
    ext_disc_2014 = get_extensions_and_discoveries_total(2014)
    pud_2013 = get_proved_undeveloped_reserves_total(2013)
    pud_2014 = get_proved_undeveloped_reserves_total(2014)

    # Perform the calculation
    numerator = ext_disc_2014 + pud_2013
    percentage = (numerator / pud_2014) * 100

    # Return formatted answer (one decimal place followed by "%")
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan that solves the Devon Energy PUD percentage question.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
