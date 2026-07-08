import argparse
import re
import json

SCENARIO_WITH_TABLE = """
organizational structure a key enabler of the republic way operating model is our organizational structure that fosters a high performance culture by maintaining 360-degree accountability and full profit and loss responsibility with local management , supported by a functional structure to provide subject matter expertise .
this structure allows us to take advantage of our scale by coordinating functionally across all of our markets , while empowering local management to respond to unique market dynamics .
our senior management evaluates , oversees and manages the financial performance of our operations through two field groups , referred to as group 1 and group 2 .
group 1 primarily consists of geographic areas located in the western united states , and group 2 primarily consists of geographic areas located in the southeastern and mid-western united states , and the eastern seaboard of the united states .
... (text truncated for brevity) ...

----
Table:

||approximate number of vehicles|approximate average age|
|-|-|-|
|residential|7000|7.5|
|small-container|4700|7.0|
|large-container|4300|8.8|
|total|16000|7.7|
----

onefleet , our standardized vehicle maintenance program , enables us to use best practices for fleet management , truck care and maintenance .
through standardization of core functions , we believe we can minimize variability .
"""

def extract_vehicles_from_table(text: str):
    """Parse the markdown like table and return a mapping of line_of_business -> number_of_vehicles (int)."""
    # Find the section between the two table delimiter lines "----"
    sections = text.split("----")
    if len(sections) < 3:
        raise ValueError("Table section not found in the scenario text")
    # The table is expected to be in sections[1]
    table_text = sections[1]
    # Split lines, locate the line that starts with |residential| etc.
    vehicle_data = {}
    for line in table_text.splitlines():
        line = line.strip()
        # We expect lines like: |residential|7000|7.5|
        if not line.startswith("|"):
            continue
        # Split by pipe but drop the first empty due to leading pipe and last empty due to trailing pipe
        parts = [p.strip() for p in line.split("|")][1:-1]
        if len(parts) < 2:
            continue
        category = parts[0].lower()
        # detect if numeric
        try:
            num_vehicles = int(parts[1].replace(",", ""))
        except ValueError:
            continue
        vehicle_data[category] = num_vehicles
    if not vehicle_data:
        raise ValueError("Failed to parse any vehicle data from the table")
    return vehicle_data


def compute_ratio(vehicle_data, numerator_key="residential", denominator_key="large-container"):
    numerator = vehicle_data.get(numerator_key)
    denominator = vehicle_data.get(denominator_key)
    if numerator is None or denominator is None:
        raise KeyError("Required categories not found in the vehicle data")
    ratio = numerator / denominator
    # Round to two decimal places as in expected answer 1.63
    return round(ratio, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute the ratio of residential to large-container vehicles.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    vehicle_data = extract_vehicles_from_table(SCENARIO_WITH_TABLE)
    result = compute_ratio(vehicle_data)
    # Write the result as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
