import argparse
import re
import statistics

# Scenario description containing the table (for the purpose of the initial solution we embed the snippet)
SCENARIO_TEXT = """
|year ended december 31in millions|2013|2012|
|-|-|-|
|net interest income|$ 31|$ 38|
|noninterest income|286|272|
|total customer-related trading revenue|$ 317|$ 310|
|securities underwriting and trading ( a )|$ 78|$ 100|
|foreign exchange|94|92|
|financial derivatives and other|145|118|
|total customer-related trading revenue|$ 317|$ 310|
"""

def extract_numbers_from_row(row_text: str):
    """Utility to extract all numeric values (ints or floats) from a table row string."""
    # Remove anything that is not digit, dot or pipe or minus sign or space or comma or dollar
    cleaned = row_text.replace("$", "")
    # Split by pipe and take columns after the descriptor
    parts = [p.strip() for p in cleaned.split("|") if p.strip()]
    # parts[0] is the descriptor (e.g., 'foreign exchange'), the rest are the numeric columns
    numeric_values = []
    for token in parts[1:]:
        # Remove commas that may appear in thousands separators and any trailing annotations
        token_clean = re.sub(r"[^0-9.\-]", "", token)
        if token_clean:
            try:
                numeric_values.append(float(token_clean))
            except ValueError:
                pass
    return numeric_values

def main():
    # Locate the row containing 'foreign exchange'
    pattern = re.compile(r"^\|?\s*foreign exchange[^\n]*", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(SCENARIO_TEXT)
    if not match:
        raise ValueError("Foreign exchange row not found in the scenario text.")

    fx_row = match.group(0)
    numbers = extract_numbers_from_row(fx_row)
    if len(numbers) < 2:
        raise ValueError("Expected at least two numeric values for foreign exchange income.")

    # We are interested in the 2013 and 2012 values (two numbers we extracted)
    average_fx_income = statistics.mean(numbers[:2])  # first two values correspond to 2013 and 2012
    # The question specifies the answer should be in millions with no extra formatting other than the number
    answer = str(int(round(average_fx_income)))
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for foreign exchange income average.")
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer.")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(result)
