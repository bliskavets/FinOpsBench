import re
import argparse
import sys

# Full scenario text including table (as provided in the prompt)
SCENARIO = """
notes to consolidated financial statements note 9 .
collateralized agreements and financings collateralized agreements are securities purchased under agreements to resell ( resale agreements or reverse repurchase agreements ) and securities borrowed .
collateralized financings are securities sold under agreements to repurchase ( repurchase agreements ) , securities loaned and other secured financings .
...
----
Table:

|in millions|as of december 2012|as of december 2011|
|-|-|-|
|securities purchased under agreements toresell1|$ 141334|$ 187789|
|securities borrowed2|136893|153341|
|securities sold under agreements torepurchase1|171807|164502|
|securitiesloaned2|13765|7182|
----

in millions 2012 2011 securities purchased under agreements to resell 1 $ 141334 $ 187789 securities borrowed 2 136893 153341 securities sold under agreements to repurchase 1 171807 164502 securities loaned 2 13765 7182 1 .
substantially all resale and repurchase agreements are carried at fair value under the fair value option .
"""

LABEL_PATTERN = re.compile(r"securities purchased under agreements to\s*resell", re.IGNORECASE)
NUMBER_PATTERN = re.compile(r"[\$]?\s*([0-9]{1,3}(?:,[0-9]{3})*|[0-9]+)")

def extract_numbers(text: str):
    """Locate the row describing securities purchased under agreements to resell and
    return the 2012 and 2011 figures as integers (in millions).
    The function searches for the label first and then captures the first two numbers
    that follow it in the text.
    """
    # Search for the label position
    match = LABEL_PATTERN.search(text)
    if not match:
        raise ValueError("Could not find the required row in the scenario text.")

    # Slice text from the end of the match to capture the numbers that follow
    tail = text[match.end():]

    # Find all numbers in the tail (they appear as $ 141334 or 187789 etc.)
    nums = NUMBER_PATTERN.findall(tail)
    if len(nums) < 2:
        raise ValueError("Could not extract the two required numbers after the label.")

    # The first two numbers correspond to 2012 and 2011 respectively in the provided table order
    def clean(n: str) -> int:
        return int(n.replace(',', ''))

    val_2012 = clean(nums[0])
    val_2011 = clean(nums[1])
    return val_2012, val_2011

def compute_change(val_2012: int, val_2011: int) -> int:
    """Return the change from 2011 to 2012 (2012 - 2011)."""
    return val_2012 - val_2011


def main():
    parser = argparse.ArgumentParser(description="Compute change in securities purchased under agreements to resell between 2011 and 2012.")
    parser.add_argument('--output', required=True, help='Path to the output file that will contain the answer')
    args = parser.parse_args()

    val_2012, val_2011 = extract_numbers(SCENARIO)
    change = compute_change(val_2012, val_2011)

    # Write answer as plain string
    with open(args.output, 'w') as f:
        f.write(str(change))

if __name__ == "__main__":
    main()
