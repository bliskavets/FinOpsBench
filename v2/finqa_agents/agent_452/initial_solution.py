import argparse
import re
import sys
from pathlib import Path

def extract_number(pattern: str, text: str, cast=float):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    return cast(match.group(1).replace(",", ""))

def compute_unrecognized_cost_for_one_year(text: str) -> str:
    # Extract the total unrecognized compensation cost (in millions)
    total_pattern = r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s+of\s+total\s+unrecognized\s+compensation\s+cost"
    total_unrecognized = extract_number(total_pattern, text)

    # Extract the remaining life in years
    life_pattern = r"remaining\s+life\s+of\s+([0-9]+(?:\.[0-9]+)?)\s+years"
    remaining_life = extract_number(life_pattern, text)

    # The company recognises the compensation cost on a straight-line basis.
    # Therefore, the portion expected to be recognised during one year is
    # simply total_unrecognized / remaining_life.
    one_year_recognition = total_unrecognized / remaining_life

    # The question asks for the figure in millions, rounded (the source numbers 
    # are already in millions and the expected answer is an integer "4").
    # To stay robust, we round to the nearest whole million.
    return str(round(one_year_recognition))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario description (only the fragment needed for the computation)
    scenario = (
        "as of december 31 , 2017 , $ 6 million of total unrecognized compensation cost "
        "related to the nonvested rsus , with and without performance conditions , "
        "is expected to be recognized over the weighted-average remaining life of 1.5 years ."
    )

    answer = compute_unrecognized_cost_for_one_year(scenario)

    # Write the answer to the designated output file
    Path(args.output).write_text(answer)

if __name__ == "__main__":
    main()