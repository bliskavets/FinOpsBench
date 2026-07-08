import argparse
import re
import textwrap


def parse_exercise_price(text: str) -> float:
    """Locate the sentence that mentions the option exercise price and return it as a float.

    We look for the phrase "exercise price" (case–insensitive) and then search the same
    line for the first US-dollar amount (e.g. "$108.20").
    """
    # simple line-by-line search first – far more robust than a single giant regex
    for line in text.splitlines():
        if "exercise price" in line.lower():
            dollar_match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", line)
            if dollar_match:
                return float(dollar_match.group(1))

    # fallback – very defensive, just in case the amount wraps onto the next line
    m = re.search(r"exercise price[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)", text, re.IGNORECASE)
    if m:
        return float(m.group(1))

    raise ValueError("Exercise price not found in the scenario text")


def parse_options_for_officer(table_markdown: str, officer_name: str) -> int:
    """Parse the simple two-column markdown table and return the integer value for the officer."""
    capture = False
    for raw_line in table_markdown.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith('|') and officer_name.lower() in line.lower():
            # drop leading and trailing '|', split on '|', strip whitespace
            cells = [c.strip() for c in line.strip('|').split('|')]
            if len(cells) >= 2:
                # second column is the option amount, remove commas just in case
                value_str = cells[1].replace(',', '')
                try:
                    return int(value_str)
                except ValueError:
                    pass  # keep searching – malformed row
    raise ValueError(f"Could not find row for officer: {officer_name}")


def compute_total_value_millions(number_options: int, exercise_price: float) -> float:
    """Calculate and round to a single decimal place as required."""
    return round(number_options * exercise_price / 1_000_000, 1)


# ---------------------------------------------------------------------------
# Full scenario text (verbatim) – **kept inside the code only for the
# initial-solution step**.  Note that in later steps the agent itself will *not*
# see this string – it is for deterministic unit-test style extraction only.
# ---------------------------------------------------------------------------
SCENARIO = textwrap.dedent("""
for purposes of determining entergy corporation's relative performance for the 2006-2008 period , the committee used the philadelphia utility index as the peer group .
based on market data and the recommendation of management , the committee compared entergy corporation's total shareholder return against the total shareholder return of the companies that comprised the philadelphia utility index .
based on a comparison of entergy corporation's performance relative to the philadelphia utility index as described above , the committee concluded that entergy corporation had exceeded the performance targets for the 2006-2008 performance cycle with entergy finishing in the first quartile which resulted in a payment of 250% ( 250 % ) of target ( the maximum amount payable ) .
...
see the 2008 option exercises and stock vested table for the amount paid to each of the named executive officers for the 2006-2008 performance unit cycle .
...
The exercise price for each option was $ 108.20 , which was the closing fair market value of entergy corporation common stock on the date of grant.
...
----
Table:

|named exeutive officer|stock options|
|-|-|
|j . wayne leonard|175000|
|leo p . denault|50000|
|richard j . smith|35000|
|e . renae conley|15600|
|hugh t . mcdonald|7000|
|haley fisackerly|5000|
|joseph f . domino|7000|
|roderick k . west|8000|
|theodore h . bunting jr .|18000|
|carolyn shanks|7000|
----
...
""")


def main():
    parser = argparse.ArgumentParser(description="Compute total value of stock options for a specified officer, based solely on the scenario text.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # 1. Extract exercise price
    price = parse_exercise_price(SCENARIO)

    # 2. Extract option count for J. Wayne Leonard from the embedded markdown table
    options = parse_options_for_officer(SCENARIO, "j . wayne leonard")

    # 3. Compute total value in millions (rounded to one decimal place per the sample answer)
    total_value_millions = compute_total_value_millions(options, price)

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(str(total_value_millions))


if __name__ == "__main__":
    main()