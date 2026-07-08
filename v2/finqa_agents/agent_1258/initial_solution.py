import argparse
import re

# Scenario description containing the table (only the relevant part is included for parsing)
SCENARIO_WITH_TABLE = """
|$ in millions|as of december 2015|as of december 2014|
|-|-|-|
|global core liquid assets ( gcla )|$ 199120|$ 182947|
|other cash|9180|7805|
|gcla and cash|208300|190752|
|secured client financing|221325|210641|
|inventory|208836|230667|
|secured financing agreements|63495|74767|
|receivables|39976|47317|
|institutional client services|312307|352751|
|public equity|3991|4041|
|private equity|16985|17979|
|debt1|23216|24768|
|loans receivable2|45407|28938|
|other|4646|3771|
|investing & lending|94245|79497|
|total inventory and related assets|406552|432248|
|other assets|25218|22201|
|total assets|$ 861395|$ 855842|
"""


def extract_numeric(value: str) -> int:
    """Clean a dollar/comma separated amount and return it as int."""
    # Keep digits only
    digits_only = re.sub(r"[^0-9]", "", value)
    return int(digits_only) if digits_only else 0


def get_receivables_change(table_markdown: str) -> int:
    """Return change in receivables between 2014 and 2015 (2015 - 2014)."""
    for line in table_markdown.splitlines():
        if line.lower().startswith("|receivables"):
            parts = [p.strip() for p in line.strip().split("|") if p.strip()]
            # parts[0] -> 'receivables', parts[1] -> 2015 amount, parts[2] -> 2014 amount
            amount_2015 = extract_numeric(parts[1])
            amount_2014 = extract_numeric(parts[2])
            return amount_2015 - amount_2014
    raise ValueError("Receivables row not found in the table.")


def compute_cfo_effect_from_receivables_change(table_markdown: str) -> int:
    """Cash flow from operating activities impact: a decrease in receivables increases cash flow."""
    change = get_receivables_change(table_markdown)  # 2015 - 2014
    # If receivables decrease (negative change), cash flow increases by the absolute value.
    # Therefore, CFO effect is the negative of the change.
    return -change


def main():
    parser = argparse.ArgumentParser(description="Compute CFO effect from receivables change.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    cfo_effect = compute_cfo_effect_from_receivables_change(SCENARIO_WITH_TABLE)

    # Write the result as a plain number (string)
    with open(args.output, "w") as f:
        f.write(str(cfo_effect))


if __name__ == "__main__":
    main()