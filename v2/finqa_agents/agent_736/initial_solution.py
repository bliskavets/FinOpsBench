import argparse
import re


def extract_number(table_text: str, label: str) -> int:
    """Extract numeric amount that appears in the markdown table row starting with *label*.

    Table rows look like one of the following patterns (whitespace can vary):
        |current assets|$ 164|
        |noncurrent assets|103|

    The dollar sign may or may not be present, so we make it optional.
    """
    # Build a regex that looks for a pipe, the label (case-insensitive), another pipe,
    # an *optional* dollar sign, then capture the number.
    pattern = rf"\|\s*{re.escape(label)}\s*\|\s*\$?\s*([0-9,]+)\s*\|"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if match is None:
        raise ValueError(f"Could not find value for '{label}' in the provided table text.")
    return int(match.group(1).replace(",", ""))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # --- Scenario markdown table (copied verbatim from the prompt) ---
    scenario_table = """
|( in millions )|2008|
|-|-|
|current assets|$ 164|
|noncurrent assets|103|
|total assets|267|
|current liabilities|62|
|noncurrent liabilities|199|
|total liabilities|261|
|net assets held for sale|$ 6|
"""

    current_assets = extract_number(scenario_table, "current assets")
    current_liabilities = extract_number(scenario_table, "current liabilities")

    working_capital = current_assets - current_liabilities  # 164 - 62 = 102

    with open(args.output, "w", encoding="utf-8") as f:
        # Keep the answer formatting consistent with the expected answer.
        f.write(f"$ {working_capital}")


if __name__ == "__main__":
    main()