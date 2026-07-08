import re, argparse, json, sys, textwrap

def extract_reserve_numbers(text: str):
    """Extract the two reserve for unfunded commitments numbers from the scenario text.
    Returns a tuple (reserve_2008, reserve_2007) as integers in millions.
    """
    # Remove line breaks to simplify regex search across lines
    compact = " ".join(text.split())

    # Regex pattern to capture two amounts mentioned in the sentence
    # Example portion: "reserve for unfunded commitments totaling $ 195 million and $ 95 million"
    pattern = re.compile(
        r"reserve\s+for\s+unfunded\s+commitments\s+totaling\s*\$\s*([\d,]+)\s*million\s+and\s*\$\s*([\d,]+)\s*million",
        re.IGNORECASE,
    )

    match = pattern.search(compact)
    if not match:
        raise ValueError("Could not locate reserve for unfunded commitments in the scenario text.")

    reserve_2008 = int(match.group(1).replace(",", ""))
    reserve_2007 = int(match.group(2).replace(",", ""))
    return reserve_2008, reserve_2007


def main():
    parser = argparse.ArgumentParser(description="Initial solution for calculating total unfunded commitments.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # The scenario description provided (table not needed for this specific extraction)
    scenario_text = textwrap.dedent(
        """
        notes to consolidated financial statements fifth third bancorp 81 vii held by the trust vii bear a fixed rate of interest of 8.875% ( 8.875 % ) until may 15 , 2058 .
        thereafter , the notes pay a floating rate at three-month libor plus 500 bp .
        the bancorp entered into an interest rate swap to convert $ 275 million of the fixed-rate debt into floating .
        at december 31 , 2008 , the rate paid on the swap was 6.05% ( 6.05 % ) .
        ... (full scenario text omitted for brevity in this inline comment) ...
        as of december 31 , 2008 and 2007 , the bancorp had a reserve for unfunded commitments totaling $ 195 million and $ 95 million , respectively , included in other liabilities in the consolidated balance sheets .
        standby and commercial letters of credit are conditional commitments issued to guarantee the performance of a customer to a third party .
        """
    )

    reserve_2008, reserve_2007 = extract_reserve_numbers(scenario_text)

    total_unfunded_reserve = reserve_2008 + reserve_2007  # in millions

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(total_unfunded_reserve))


if __name__ == "__main__":
    main()
