import argparse, re, json, math, textwrap, sys, os

def extract_number(num_str):
    # remove anything that is not digit or minus
    digits = re.sub(r"[^0-9]", "", num_str)
    return int(digits)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The scenario text (excerpt) containing the markdown-like table.
    scenario_text = textwrap.dedent(
        """
        |type of property|net operating income ( noi ) ( 1 )|percentage of noi|number of properties|
        |-|-|-|-|
        |triple-net|$ 1208860|50.3% ( 50.3 % )|631|
        |seniors housing operating|814114|33.9% ( 33.9 % )|420|
        |outpatient medical|380264|15.8% ( 15.8 % )|262|
        |totals|$ 2403238|100.0% ( 100.0 % )|1313|
        """
    )

    # Extract the line for triple-net and totals
    triple_match = re.search(r"\|triple-net\|[^|]*\|[^|]*\|([^|]*)\|", scenario_text, re.IGNORECASE)
    total_match   = re.search(r"\|totals\|[^|]*\|[^|]*\|([^|]*)\|", scenario_text, re.IGNORECASE)

    if not triple_match or not total_match:
        raise ValueError("Could not locate necessary rows in the table.")

    triple_properties = extract_number(triple_match.group(1))
    total_properties  = extract_number(total_match.group(1))

    portion = (triple_properties / total_properties) * 100
    # Round to one decimal place following conventional rounding rules.
    portion_rounded = round(portion + 1e-8, 1)  # tiny epsilon for floating precision

    answer = f"{portion_rounded}%"

    # Write the answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()