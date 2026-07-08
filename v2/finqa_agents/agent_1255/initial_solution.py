import argparse
import re

SCENARIO = r"""
on-balance sheet securitizations the company engages in on-balance sheet securitizations .
these are securitizations that do not qualify for sales treatment ; thus , the assets remain on the company 2019s balance sheet .
THE FOLLOWING TABLE PRESENTS THE CARRYING AMOUNTS AND CLASSIFICATION OF CONSOLIDATED ASSETS AND LIABILITIES TRANSFERRED IN TRANSACTIONS FROM THE CONSUMER CREDIT CARD , STUDENT LOAN , MORTGAGE AND AUTO BUSINESSES , ACCOUNTED FOR AS SECURED BORROWINGS : IN BILLIONS OF DOLLARS DECEMBER 31 , DECEMBER 31 .

----
Table:

|in billions of dollars|december 31 2008|december 31 2007|
|-|-|-|
|cash|$ 0.3|$ 0.1|
|available-for-sale securities|0.1|0.2|
|loans|7.5|7.4|
|allowance for loan losses|-0.1 ( 0.1 )|-0.1 ( 0.1 )|
|total assets|$ 7.8|$ 7.6|
|long-term debt|$ 6.3|$ 5.8|
|other liabilities|0.3|0.4|
|total liabilities|$ 6.6|$ 6.2|
----
"""


def extract_number(cell: str) -> float:
    """Convert a table cell string like '$ 0.3' or '0.1' to float 0.3"""
    # remove common non-numeric characters
    cell = cell.strip()
    # remove dollar signs and parentheses, commas
    cell = cell.replace("$", "").replace(",", "")
    # If the number is shown as something like '-0.1 ( 0.1 )', keep the first part before space or '('.
    cell = re.split(r"[\s(]", cell)[0]
    try:
        return float(cell)
    except ValueError:
        # fallback, if malformed just return 0
        return 0.0


def compute_change(text: str) -> str:
    """Find the available-for-sale securities row, compute 2008-2007 change, format w/o leading zero."""
    target = "|available-for-sale securities|"
    for line in text.splitlines():
        if line.lower().startswith(target):
            parts = line.split("|")
            if len(parts) >= 4:
                val_2008 = extract_number(parts[2])
                val_2007 = extract_number(parts[3])
                change = val_2008 - val_2007
                # format like '-.1' without leading zero
                formatted = f"{change:.1f}"  # produces '-0.1'
                formatted = formatted.replace("-0.", "-.").replace("0.", ".") if formatted.startswith("-0") else formatted.replace("0.", ".")
                # Ensure we keep sign for negative numbers and don't drop for positive decimals
                if formatted.startswith("."):  # positive without leading zero
                    formatted = "." + formatted[1:]
                return formatted
    raise ValueError("Target row not found in scenario text")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_change(SCENARIO)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()