import argparse
import re
import sys

# Helper function to convert written numbers to integers
def word_to_int(word: str) -> int:
    """Convert a written number (e.g. 'eight') or a digit string to int."""
    word = word.strip().lower()
    if word.isdigit():
        return int(word)
    # minimal mapping sufficient for the scenario
    text2num = {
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
        "eleven": 11,
        "twelve": 12,
        "thirteen": 13,
        "fourteen": 14,
        "fifteen": 15,
        "sixteen": 16,
        "seventeen": 17,
        "eighteen": 18,
        "nineteen": 19,
        "twenty": 20,
        "thirty": 30,
        "forty": 40,
        "fifty": 50,
        "sixty": 60,
        "seventy": 70,
        "eighty": 80,
        "ninety": 90,
        "hundred": 100,
    }
    return text2num.get(word, None)


def extract_numerator(text: str) -> int:
    """Extract the number of days with gains exceeding $200 million."""
    pattern = r"gains on\s+([a-z\-]+|\d+)\s+days exceeding"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find numerator in text.")
    raw_num = match.group(1)
    num = word_to_int(raw_num)
    if num is None:
        raise ValueError(f"Cannot interpret numerator '{raw_num}'.")
    return num


def extract_denominator(text: str) -> int:
    """Extract the total number of trading days considered."""
    pattern = r"of the\s+(\d+)\s+days in this period"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find denominator in text.")
    return int(match.group(1))


def compute_frequency(numerator: int, denominator: int) -> str:
    """Return frequency as a percentage with one decimal place and '%' sign."""
    percentage = (numerator / denominator) * 100
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for JPM question")
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    # Scenario description provided directly (would normally be read from an input source)
    scenario_text = (
        "jpmorgan chase & co./2012 annual report 167 the chart shows that for year ended december 31 , 2012 , "
        "the firm posted market risk related gains on 220 of the 261 days in this period , with gains on eight days "
        "exceeding $ 200 million . the chart includes year to date losses incurred in the synthetic credit portfolio . "
        "cib and credit portfolio posted market risk-related gains on 254 days in the period . the inset graph looks "
        "at those days on which the firm experienced losses and depicts the amount by which var exceeded the actual "
        "loss on each of those days . of the losses that were sustained on the 41 days of the 261 days in the trading "
        "period , the firm sustained losses that exceeded the var measure on three of those days . these losses in "
        "excess of the var all occurred in the second quarter of 2012 and were due to the adverse effect of market "
        "movements on risk positions in the synthetic credit portfolio held by cio ."
    )

    # Extract relevant figures
    numerator = extract_numerator(scenario_text)
    denominator = extract_denominator(scenario_text)

    answer = compute_frequency(numerator, denominator)

    # Write the answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()