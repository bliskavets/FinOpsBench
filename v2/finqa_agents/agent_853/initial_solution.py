import argparse
import textwrap


def parse_table(scenario: str):
    """Locate the markdown table inside *scenario* and return a list of rows.

    A row is represented as a list of strings (the cell contents with whitespace
    trimmed). We look for a block that starts with the literal line ``Table:``
    and is wrapped by two ``----`` delimiters. This is **tailored** to the
    scenario layout used in the task description and is therefore reliable for
    that input while still being modestly generic.
    """
    lines = [l.rstrip("\n") for l in scenario.splitlines()]

    # 1️⃣  Find the opening "----" _after_ the line containing "Table:" ---------
    table_anchor = None
    for idx, line in enumerate(lines):
        if line.strip() == "Table:":
            table_anchor = idx
            break
    if table_anchor is None:
        raise ValueError("Could not find the line 'Table:' in scenario text")

    start_delim = None
    for idx in range(table_anchor, len(lines)):
        if lines[idx].strip().startswith("----"):
            start_delim = idx
            break
    if start_delim is None:
        raise ValueError("Opening table delimiter '----' not found")

    # 2️⃣  Collect lines until the next "----" ---------------------------------
    rows_raw = []
    for idx in range(start_delim + 1, len(lines)):
        if lines[idx].strip().startswith("----"):
            break  # reached the end of the table block
        # keep only markdown lines that actually look like table rows
        if "|" in lines[idx]:
            rows_raw.append(lines[idx])

    # 3️⃣  Parse each markdown row into list-of-cells ---------------------------
    rows = []
    for raw in rows_raw:
        # A markdown row starts and ends with a pipe; remove empties after split
        cells = [cell.strip() for cell in raw.split("|")][1:-1]
        if cells:  # non-empty row
            rows.append(cells)
    return rows


def extract_counts(rows):
    """From the parsed rows return a dict mapping *asset_name* → *count* (int)."""
    counts = {}
    for cells in rows:
        if len(cells) < 2:
            continue  # skip malformed rows
        asset_name = cells[0].lower()
        # The column labelled "number" is the 2nd column (index 1)
        try:
            number = int(cells[1])
        except ValueError:
            # header separator row or something else; skip
            continue
        counts[asset_name] = number
    if not counts:
        raise ValueError("No numeric rows were extracted from table")
    return counts


def compute_liquids_percentage(counts):
    """Compute percentage of *liquids* facilities among all facilities."""
    # Identify the key that corresponds to liquids terminals
    liquids_key = None
    for k in counts:
        if "liquids" in k:
            liquids_key = k
            break
    if liquids_key is None:
        raise ValueError("Could not locate liquids terminals row in counts")

    liquids = counts[liquids_key]
    total = sum(counts.values())
    percentage = round(liquids / total * 100, 2)
    # format with two decimal places followed by a percent symbol
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of storage facilities that are liquids terminals.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Embedded scenario text (including markdown table) --------------------
    # ---------------------------------------------------------------------
    scenario = textwrap.dedent(
        """
        ( c ) effective january 1 , 2019 , these assets were transferred from the products pipelines business segment to the natural gas pipelines business segment .
        ( d ) effective january 1 , 2019 , a small number of terminals were transferred between the products pipelines and terminals business segments .
        competition our products pipelines 2019 pipeline operations compete against proprietary pipelines owned and operated by major oil companies , other independent products pipelines , trucking and marine transportation firms ( for short-haul movements of products ) and railcars .
        our products pipelines 2019 terminal operations compete with proprietary terminals owned and operated by major oil companies and other independent terminal operators , and our transmix operations compete with refineries owned by major oil companies and independent transmix facilities .
        terminals our terminals business segment includes the operations of our refined petroleum product , crude oil , chemical , ethanol and other liquid terminal facilities ( other than those included in the products pipelines business segment ) and all of our petroleum coke , metal and ores facilities .
        our terminals are located throughout the u.s .
        and in portions of canada .
        we believe the location of our facilities and our ability to provide flexibility to customers help attract new and retain existing customers at our terminals and provide expansion opportunities .
        we often classify our terminal operations based on the handling of either liquids or dry-bulk material products .
        in addition , terminals 2019 marine operations include jones act-qualified product tankers that provide marine transportation of crude oil , condensate and refined petroleum products between u.s .
        ports .
        the following summarizes our terminals business segment assets , as of december 31 , 2018 : number capacity ( mmbbl ) .

        ----
        Table:

        ||number|capacity ( mmbbl )|
        |-| -|-|
        |liquids terminals ( a )|52|89.6|
        |bulk terminals|34|2014|
        |jones act tankers|16|5.3|
        ----

        _______ ( a ) effective january 1 , 2019 , a small number of terminals were transferred between the terminals and products pipelines business segments .
        competition we are one of the largest independent operators of liquids terminals in north america , based on barrels of liquids terminaling capacity .
        our liquids terminals compete with other publicly or privately held independent liquids terminals , and terminals owned by oil , chemical , pipeline , and refining companies .
        our bulk terminals compete with numerous independent terminal operators , terminals owned by producers and distributors of bulk commodities , stevedoring companies and other industrial companies opting not to outsource terminaling services .
        in some locations , competitors are smaller , independent operators with lower cost structures .
        our jones act-qualified product tankers compete with other jones act qualified vessel fleets .
        our co2 business segment produces , transports , and markets co2 for use in enhanced oil recovery projects as a flooding medium for recovering crude oil from mature oil fields .
        our co2 pipelines and related assets allow us to market a complete package of co2 supply and transportation services to our customers .
        we also hold ownership interests in several oil-producing fields and own a crude oil pipeline , all located in the permian basin region of west texas. .
        """
    )

    # ---------------------------------------------------------------------
    # Core logic -----------------------------------------------------------
    # ---------------------------------------------------------------------
    rows = parse_table(scenario)
    counts = extract_counts(rows)
    answer = compute_liquids_percentage(counts)

    # ---------------------------------------------------------------------
    # Persist answer -------------------------------------------------------
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
