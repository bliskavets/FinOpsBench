import argparse
import textwrap

# We embed the scenario description (including the markdown-like table) exactly as provided
SCENARIO = textwrap.dedent(
    """
    table of contents item 1b .
    unresolved staff comments item 2 .
    properties a summary of our significant locations at december 31 , 2015 is shown in the following table .
    square footage amounts are net of space that has been sublet or is part of a facility restructuring. .

    ----
    Table:

    |location|approximate square footage|
    |-|-|
    |alpharetta georgia|260000|
    |jersey city new jersey|109000|
    |arlington virginia|102000|
    |sandy utah|66000|
    |menlo park california|63000|
    |new york new york|52000|
    ----

    all facilities are leased at december 31 , 2015 .
    all of our facilities are used by either our trading and investing or balance sheet management segments , in addition to the corporate/other category .
    all other leased facilities with space of less than 25000 square feet are not listed by location .
    in addition to the significant facilities above , we also lease all 30 regional branches , ranging in space from approximately 2500 to 8000 square feet .
    item 3 .
    legal proceedings information in response to this item can be found under the heading "legal matters" in note 19 2014 commitments , contingencies and other regulatory matters to part ii .
    item 8 .
    financial statements and supplementary data in this annual report and is incorporated by reference into this item .
    item 4 .
    mine safety disclosures not applicable. .
    """
)


def extract_table(text: str):
    """Return a list of rows extracted from the markdown table in the text.

    Each row is (location:str, sqft:int).
    """
    lines = [line.strip() for line in text.splitlines()]
    inside = False
    rows = []
    for line in lines:
        # Detect the beginning of the table (first line starting with '|location')
        if line.startswith("|location"):
            inside = True
            continue  # skip header
        if not inside:
            continue
        # Stop at the first line that does not start with '|'
        if not line.startswith("|"):
            break
        # ignore the separator line "|-|-|"
        if set(line) <= {"|", "-"}:
            continue
        parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(parts) != 2:
            continue  # malformed line, ignore
        location, sqft_str = parts
        try:
            sqft = int(sqft_str.replace(",", ""))
        except ValueError:
            continue  # skip if not integer
        rows.append((location.lower(), sqft))
    return rows


def compute_ratio(rows, loc_a, loc_b):
    mapping = {loc: sqft for loc, sqft in rows}
    sqft_a = mapping[loc_a]
    sqft_b = mapping[loc_b]
    ratio = sqft_a / sqft_b
    # Round to 2 decimals as in the expected answer
    return round(ratio, 2)


def main(output_path: str):
    rows = extract_table(SCENARIO)
    ratio = compute_ratio(rows, "alpharetta georgia", "jersey city new jersey")
    answer = f"{ratio:.2f}"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)