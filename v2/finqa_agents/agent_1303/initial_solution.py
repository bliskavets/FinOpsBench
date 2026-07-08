import argparse, re, textwrap, json, sys, os

def extract_numeric(cell: str) -> float:
    """Convert a cell such as "$ 15,135" or "15135" to float 15135.0"""
    # remove dollar signs, commas, parentheses, percentage marks and spaces
    cleaned = re.sub(r"[\$,()%]", "", cell)
    cleaned = cleaned.replace(" ", "")
    if cleaned == "":
        raise ValueError(f"Cannot extract number from cell: {cell}")
    return float(cleaned)


def main():
    parser = argparse.ArgumentParser(description="Compute answer.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # The scenario description (excerpt containing the table). In a real setting this would be provided.
    scenario_with_table = textwrap.dedent(
        """
        |in millions of dollars|2009|2008|2007|% (  % ) change 2009 vs . 2008|% (  % ) change 2008 vs . 2007|
        |-|-|-|-|-|-|
        |net interest revenue|$ 432|$ 1224|$ 908|( 65 ) % (  % )|35% ( 35 % )|
        |non-interest revenue|14703|7199|9751|nm|-26 ( 26 )|
        |total revenues net of interest expense|$ 15135|$ 8423|$ 10659|80% ( 80 % )|( 21 ) % (  % )|
        |total operating expenses|$ 3350|$ 9236|$ 7960|( 64 ) % (  % )|16% ( 16 % )|
        |net credit losses|$ 3|$ 10|$ 2014|( 70 ) % (  % )|2014|
        |credit reserve build/ ( release )|36|8|4|nm|100% ( 100 % )|
        |provision for unfunded lending commitments|-5 ( 5 )|2014|2014|2014|2014|
        |provision for benefits and claims|$ 155|$ 205|$ 154|( 24 ) % (  % )|33% ( 33 % )|
        |provisions for loan losses and for benefits and claims|$ 189|$ 223|$ 158|( 15 ) % (  % )|41% ( 41 % )|
        |income ( loss ) from continuing operations before taxes|$ 11596|$ -1036 ( 1036 )|$ 2541|nm|nm|
        |income taxes ( benefits )|4489|-272 ( 272 )|834|nm|nm|
        |income ( loss ) from continuing operations|$ 7107|$ -764 ( 764 )|$ 1707|nm|nm|
        |net income ( loss ) attributable to noncontrolling interests|12|-179 ( 179 )|35|nm|nm|
        |net income ( loss )|$ 7095|$ -585 ( 585 )|$ 1672|nm|nm|
        |eop assets ( in billions of dollars )|$ 35|$ 58|$ 56|( 40 ) % (  % )|4% ( 4 % )|
        |eop deposits ( in billions of dollars )|60|58|46|3|26|
        """
    )

    # Regex patterns for the rows we need
    pattern_non_interest = re.compile(r"\|\s*non-interest revenue\s*\|([^|]+)\|", re.IGNORECASE)
    pattern_total_revenue = re.compile(r"\|\s*total revenues net of interest expense\s*\|([^|]+)\|", re.IGNORECASE)

    non_int_match = pattern_non_interest.search(scenario_with_table)
    total_rev_match = pattern_total_revenue.search(scenario_with_table)

    if not non_int_match or not total_rev_match:
        raise RuntimeError("Required data not found in the scenario text.")

    non_int_2009_cell = non_int_match.group(1).strip()
    total_rev_2009_cell = total_rev_match.group(1).strip()

    non_int_2009 = extract_numeric(non_int_2009_cell)
    total_rev_2009 = extract_numeric(total_rev_2009_cell)

    percentage = round((non_int_2009 / total_rev_2009) * 100)
    answer = f"{percentage}%"

    # write answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
