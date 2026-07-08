import argparse
import re

SCENARIO = (
    "movement in exit cost liabilities the movement in exit cost liabilities for pmi was as follows : ( in millions ) .\n\n----\nTable:\n\n|liability balance january 1 2014|$ 308|\n|-|-|\n|charges net|391|\n|cash spent|-360 ( 360 )|\n|currency/other|-69 ( 69 )|\n|liability balance december 31 2014|$ 270|\n|charges net|68|\n|cash spent|-232 ( 232 )|\n|currency/other|-52 ( 52 )|\n|liability balance december 31 2015|$ 54|\n----\n\ncash payments related to exit costs at pmi were $ 232 million , $ 360 million and $ 21 million for the years ended december 31 , 2015 , 2014 and 2013 , respectively .\nfuture cash payments for exit costs incurred to date are expected to be approximately $ 54 million , and will be substantially paid by the end of 2017 .\n"
)

def extract_cash_payments(sentence: str):
    """Extract the list of cash payment amounts (in millions) from the provided sentence.

    Returns a list of integers in the order they appear."""
    # Find all occurrences of "$ <number> million"
    amounts = re.findall(r"\$\s*([\d,]+)\s*million", sentence, flags=re.IGNORECASE)
    # Remove commas and convert to int
    amounts = [int(a.replace(",", "")) for a in amounts]
    return amounts


def find_cash_payment_sentence(text: str):
    """Locate the sentence that contains the cash payment information."""
    #   Grab from the key phrase up to the word 'respectively'
    pattern = re.compile(r"cash payments related to exit costs.*?respectively", re.IGNORECASE | re.DOTALL)
    match = pattern.search(text)
    return match.group(0) if match else ""


def compute_difference_2015_2014(text: str):
    sentence = find_cash_payment_sentence(text)
    if not sentence:
        raise ValueError("Cash payment sentence not found in the scenario description.")

    amounts = extract_cash_payments(sentence)
    if len(amounts) < 2:
        raise ValueError("Could not extract enough payment amounts from the sentence.")

    # According to the sentence, order is 2015, 2014, 2013
    payment_2015, payment_2014 = amounts[0], amounts[1]
    difference = payment_2015 - payment_2014
    return difference


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    diff = compute_difference_2015_2014(SCENARIO)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(diff))


if __name__ == "__main__":
    main()
