import re
import json
import argparse

def extract_granted_totals(scenario_text: str) -> int:
    """Extract the three yearly granted figures from the markdown table and return their sum."""
    # Look for a markdown table row that begins with "|granted|"
    # The row looks like: |granted|192563|92729|185333|
    m = re.search(r"\|granted\|([^|]+)\|([^|]+)\|([^|]+)\|", scenario_text, flags=re.IGNORECASE)
    if not m:
        raise ValueError("Could not locate 'granted' row in the provided scenario text")

    totals = []
    for grp in m.groups():
        # remove everything except digits
        num_str = re.sub(r"[^0-9]", "", grp)
        if num_str == "":
            raise ValueError(f"No digits found in captured group: {grp}")
        totals.append(int(num_str))
    return sum(totals)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # The relevant fragment that contains the markdown table from the scenario description
    scenario_text = """
    ||2013|2012|2011|
    |-|-|-|-|
    |balance at beginning of year|2804901|2912456|2728290|
    |granted|192563|92729|185333|
    |cancelled|-3267 ( 3267 )|-200284 ( 200284 )|-1167 ( 1167 )|
    |balance at end of year|2994197|2804901|2912456|
    |vested during the year|21074|408800|66299|
    |compensation expense recorded|$ 6713155|$ 6930381|$ 17365401|
    |weighted average fair value of restricted stock granted during the year|$ 17386949|$ 7023942|$ 21768084|
    """

    total_granted = extract_granted_totals(scenario_text)

    answer = str(total_granted)

    # Write answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()