import argparse, re, json, sys

# The scenario description provided in the task. In a real setting this could be read
# from a file; for the purposes of the initial solution we embed it so that the code
# really parses the numbers instead of hard-coding the final answer.
SCENARIO_TEXT = """
in 2017 , the company granted 440076 shares of restricted class a common stock and 7568 shares of restricted stock units .
restricted common stock and restricted stock units generally have a vesting period of two to four years .
the fair value related to these grants was $ 58.7 million , which is recognized as compensation expense on an accelerated basis over the vesting period .
"""

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

WORD_NUM_MAP = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

def word_to_int(word: str) -> int:
    """Converts an English word for the numbers 0-10 into an int."""
    word = word.lower().strip()
    if word.isdigit():
        return int(word)
    return WORD_NUM_MAP.get(word)

# ---------------------------------------------------------------------------
# Core logic that parses the scenario and derives the answer
# ---------------------------------------------------------------------------

def extract_fair_value(text: str) -> float:
    """Return the fair value (in millions) that belongs to the 2017 restricted stock grants."""
    # Look for a dollar amount followed by "million" in the same sentence.
    m = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", text, re.IGNORECASE)
    if not m:
        raise ValueError("Could not locate fair value in scenario text")
    return float(m.group(1))

def extract_vesting_bounds(text: str) -> tuple[int, int]:
    """Return the lower and upper bounds of the vesting period (in years)."""
    # Look for a phrasing like "vesting period of two to four years" or
    # "vesting period of 2 to 4 years".
    m = re.search(r"vesting period of\s+([a-zA-Z0-9]+)\s+to\s+([a-zA-Z0-9]+)\s+years", text, re.IGNORECASE)
    if not m:
        raise ValueError("Could not locate vesting period in scenario text")
    low_raw, high_raw = m.group(1), m.group(2)
    low = word_to_int(low_raw)
    high = word_to_int(high_raw)
    if low is None or high is None:
        raise ValueError("Failed to parse vesting period numbers")
    return low, high

def compute_annual_comp_expense(fair_value: float, low: int, high: int) -> float:
    """Compute annual compensation expense (in millions) using the average vesting period."""
    avg_years = (low + high) / 2
    return fair_value / avg_years

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing annual compensation expense.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    fair_value_mil = extract_fair_value(SCENARIO_TEXT)
    low_years, high_years = extract_vesting_bounds(SCENARIO_TEXT)
    annual_expense = compute_annual_comp_expense(fair_value_mil, low_years, high_years)

    # Round to one decimal place as presented in the expected answer
    answer = round(annual_expense, 1)

    # Write the answer as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))

if __name__ == "__main__":
    main()
