import argparse
from pathlib import Path

# Import domain-specific helper tools
from tools import (
    get_proved_properties_carrying_amount,
    get_arobegin_amount_thousand,
    convert_thousand_to_million,
    calculate_percentage,
)


def main():
    """Derive the requested percentage and write it to the output file."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Fetch the carrying amount of proved oil & gas properties for 2017 (in millions)
    proved_carry_mln = get_proved_properties_carrying_amount(2017)

    # 2. Fetch the total carrying amount at the beginning of 2017 from the ARO roll-forward
    total_begin_thousand = get_arobegin_amount_thousand(2017)
    total_begin_mln = convert_thousand_to_million(total_begin_thousand)

    # 3. Calculate the percentage
    answer = calculate_percentage(proved_carry_mln, total_begin_mln, precision=2)

    # 4. Persist the result
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
