import re, argparse, json, sys, os

def extract_int(pattern: str, text: str):
    match = re.search(pattern, text, flags=re.I)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    # Remove commas and possible spaces
    num_str = match.group(1).replace(",", "").strip()
    return int(num_str)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of owned route miles.")
    parser.add_argument("--output", required=True, help="Path to output file where answer should be written")
    args = parser.parse_args()

    # Scenario description (excerpt containing required numbers)
    scenario_description = (
        "our network includes 32122 route miles , linking pacific coast and gulf coast ports with the midwest and eastern u.s . "
        "we own 26042 miles and operate on the remainder pursuant to trackage rights or leases ."
    )

    # Extract numbers
    total_route_miles = extract_int(r"network includes\s+([\d,]+) route miles", scenario_description)
    owned_miles = extract_int(r"we own\s+([\d,]+) miles", scenario_description)

    percentage_owned = owned_miles / total_route_miles * 100
    # Round to nearest whole number as shown in the answer (81%)
    percentage_owned_rounded = round(percentage_owned)
    answer = f"{percentage_owned_rounded}%"

    # Write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
