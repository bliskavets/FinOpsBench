import argparse
import re

SCENARIO_TEXT = """
contingencies we are exposed to certain known contingencies that are material to our investors .
... (entire scenario text including table) ...
(as provided above)
"""

# Since we only need the parts that contain the numerical values, we embed those directly to make parsing reliable.
SCENARIO_TEXT = """
|total|$ 1023|$ 2047|$ 3595|$ 8379|$ 15044|
( 3 ) we are currently committed to invest $ 120 million in private equity funds .
as of december 31 , 2018 , we have funded approximately $ 78 million of these commitments and we have approximately $ 42 million remaining to be funded which has not been included in the above table as we are unable to predict when these commitments will be paid .
"""

def extract_total_2019(text: str) -> int:
    # Look for the table row that starts with |total|
    pattern = re.compile(r"\|total\|\$?\s*([0-9,]+)")
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find 2019 total commitment in the scenario text.")
    # remove commas and convert to int
    value_str = match.group(1).replace(",", "")
    return int(value_str)


def extract_remaining_commitment(text: str) -> int:
    # Look for the sentence that mentions the remaining commitment (~$ 42 million)
    pattern = re.compile(r"approximately \$\s*([0-9,]+) million remaining", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find remaining commitment value in the scenario text.")
    value_str = match.group(1).replace(",", "")
    return int(value_str)


def main(output_path: str):
    total_2019 = extract_total_2019(SCENARIO_TEXT)
    remaining_commitment = extract_remaining_commitment(SCENARIO_TEXT)
    answer = total_2019 + remaining_commitment  # The new 2019 total

    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute total 2019 commitment including private equity fund remaining amount.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)