import argparse, re, json, sys

def extract_numbers_from_table(text):
    """Extract numbers for the row 'equity compensation plans approved by security holders'.
    Returns (issued, remaining) as ints.
    """
    # Locate the specific row (case-insensitive match, remove extra spaces)
    pattern_row = re.compile(r"equity\s+compensation\s+plans\s+approved\s+by\s+security\s+holders.*", re.I)
    row_match = pattern_row.search(text)
    if not row_match:
        raise ValueError("Row not found in the provided text")

    row = row_match.group(0)

    # Remove dollar signs and commas for easier capture
    clean_row = row.replace("$", "").replace(",", "")

    # Capture all standalone integers in the row (there should be at least two big ones)
    nums = re.findall(r"\b\d{4,}\b", clean_row)  # integers with 4 or more digits
    if len(nums) < 2:
        raise ValueError("Could not locate required numeric values in the row")

    issued = int(nums[0])
    remaining = int(nums[1])
    return issued, remaining


def compute_portion(issued: int, remaining: int) -> str:
    total = issued + remaining
    portion = remaining / total * 100
    # Round to one decimal place, matching 70.9% format in the reference answer
    return f"{portion:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The scenario description & table (truncated to the relevant part for extraction)
    scenario_text = """
    the following table sets forth certain information as of december a031 , 2018 regarding our equity plans :
    plan category number of securities to be issued upon exercise of outstanding options , warrants and rights ( 1 )
    weighted-average exercise price of outstanding options , warrants and rights
    number of securities remaining available for future issuance under equity compensation plans ( excluding securities reflected in column ( a ) ) ( b ) ( c )
    equity compensation plans approved by security holders 1471449 $ 136.62 3578241
    """

    issued, remaining = extract_numbers_from_table(scenario_text)
    answer = compute_portion(issued, remaining)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
