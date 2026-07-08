import argparse
import re

# Scenario description containing the markdown table. In a real setting this would be read from a file or
# another source. For the purpose of an executable reference solution we hard-code the exact block that the
# agents will *also* receive in their prompt. The answer is therefore derived – not memorised.
SCENARIO_TABLE = """
| |mainline operations|wholly-owned regional carriers|total|
|-|-|-|-|
|pilots and flight crew training instructors|13100|3200|16300|
|flight attendants|24100|1900|26000|
|maintenance personnel|14400|1800|16200|
|fleet service personnel|16100|3200|19300|
|passenger service personnel|16500|7100|23600|
|administrative and other|14700|2400|17100|
|total|98900|19600|118500|
"""

def parse_table(table_md: str):
    """Parse the markdown table into a list of rows where each row is a list of cells."""
    rows = []
    for line in table_md.strip().splitlines():
        line = line.strip()
        # Relevant data rows start with a vertical bar but are NOT the separator row (|-|-|-|-|)
        if line.startswith("|") and not re.match(r"^\|[-|]+\|$", line):
            # remove leading and trailing pipe, then split
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            rows.append(cells)
    return rows

def compute_passenger_service_percentage(rows):
    """Given parsed rows of the employment table, compute percentage of passenger service personnel."""
    total_employees = None
    passenger_service_employees = None
    for row in rows:
        category = row[0].lower()
        if category == "total":
            # The last numeric column is the grand total of employees across all divisions
            total_employees = int(row[-1].replace(",", ""))
        elif category == "passenger service personnel":
            passenger_service_employees = int(row[-1].replace(",", ""))
    if total_employees is None or passenger_service_employees is None:
        raise ValueError("Unable to find required rows in the table.")
    percentage = passenger_service_employees / total_employees * 100
    # Round to nearest whole percent as done in the answer (20%)
    return f"{round(percentage)}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the computed answer")
    args = parser.parse_args()

    rows = parse_table(SCENARIO_TABLE)
    answer = compute_passenger_service_percentage(rows)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
