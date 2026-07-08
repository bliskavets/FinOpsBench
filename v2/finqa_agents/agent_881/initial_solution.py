import re
import sys
from pathlib import Path

def extract_contributions(text: str):
    """Return contributions for years 2002, 2001, 2000 as ints."""
    # The sentence pattern contains three dollar-amounts separated by commas and the word 'and'
    # Example: "$ 979000 , $ 1540000 and $ 1593000"
    pattern = re.compile(r"contributed approximately\s*\$\s*([0-9,]+)\s*,\s*\$\s*([0-9,]+)\s*and\s*\$\s*([0-9,]+)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate 401(k) contribution amounts in scenario text.")
    amounts = [int(x.replace(',', '')) for x in match.groups()]
    # According to the sentence order, the amounts correspond to 2002, 2001, 2000 respectively
    return {
        2002: amounts[0],
        2001: amounts[1],
        2000: amounts[2]
    }


def calculate_percentage_change(old_val: int, new_val: int):
    return (new_val - old_val) / old_val * 100.0


def main(output_path: Path):
    scenario_text = """
american tower corporation and subsidiaries notes to consolidated financial statements 2014 ( continued ) the following table illustrates the effect on net loss and net loss per share if the company had applied the fair value recognition provisions of sfas no .
123 to stock-based compensation .
... (content truncated for brevity) ...
retirement plan 2014the company has a 401 ( k ) plan covering substantially all employees who meet certain age and employment requirements .
under the plan , the company matches 35% ( 35 % ) of participants 2019 contributions up to a maximum 5% ( 5 % ) of a participant 2019s compensation .
THE COMPANY CONTRIBUTED APPROXIMATELY $ 979000 , $ 1540000 AND $ 1593000 TO THE PLAN FOR THE YEARS ENDED DECEMBER 31 , 2002 , 2001 AND 2000 , RESPECTIVELY .
recent accounting pronouncements 2014in june 2001 , the fasb issued sfas no .
143 , 201caccounting for asset retirement obligations . 201d ...
"""
    contrib = extract_contributions(scenario_text)
    pct_change = calculate_percentage_change(contrib[2001], contrib[2002])
    # Round to one decimal place as in expected answer
    answer = f"{pct_change:.1f}%"
    output_path.write_text(answer)


if __name__ == "__main__":
    # Parse --output argument
    output_file = None
    argv = sys.argv
    if "--output" in argv:
        idx = argv.index("--output")
        try:
            output_file = argv[idx + 1]
        except IndexError:
            raise ValueError("--output flag provided without a path")
    if output_file is None:
        output_file = "answer.txt"
    main(Path(output_file))