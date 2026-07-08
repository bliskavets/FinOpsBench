import re
import argparse
import sys

SCENARIO_TEXT = (
    "net cash used by investing activities in 2013 also included $ 38.2 million for the may 13 , 2013 acquisition of challenger .\n"
    "see note 2 to the consolidated financial statements for information on the challenger acquisition .\n"
    "capital expenditures in 2013 , 2012 and 2011 totaled $ 70.6 million , $ 79.4 million and $ 61.2 million , respectively .\n"
    "capital expenditures in 2013 included continued investments related to the company 2019s execution of its strategic value creation processes around safety , quality , customer connection , innovation and rci initiatives .\n"
    "capital expenditures in all three years included spending to support the company 2019s strategic growth initiatives .\n"
    "in 2013 , the company continued to invest in new product , efficiency , safety and cost reduction initiatives to expand and improve its manufacturing capabilities worldwide .\n"
    "in 2012 , the company completed the construction of a fourth factory in kunshan , china , following the 2011 construction of a new engineering and research and development facility in kunshan .\n"
    "capital expenditures in all three years also included investments , particularly in the united states , in new product , efficiency , safety and cost reduction initiatives , as well as investments in new production and machine tooling to enhance manufacturing operations , and ongoing replacements of manufacturing and distribution equipment .\n"
    "capital spending in all three years also included spending for the replacement and enhancement of the company 2019s global enterprise resource planning ( erp ) management information systems , as well as spending to enhance the company 2019s corporate headquarters and research and development facilities in kenosha , wisconsin .\n"
)


def extract_capital_expenditures(text: str):
    """Extract the capital expenditure amounts for 2013, 2012 and 2011.

    Returns
    -------
    list[float]
        A list containing the amounts in millions for 2013, 2012, 2011 in this order.
    """
    # Regex to capture the three numbers that follow the wording "capital expenditures in 2013 , 2012 and 2011 totaled ..."
    pattern = re.compile(
        r"capital\s+expenditures\s+in\s+2013[^$]*\$\s*([\d.]+)\s+million[^$]*\$\s*([\d.]+)\s+million[^$]*\$\s*([\d.]+)\s+million",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate capital expenditure figures in the provided scenario text.")

    # Convert captured strings to float
    return [float(match.group(i)) for i in range(1, 4)]


def compute_average(values):
    """Compute average of list of numbers rounded to one decimal place."""
    if not values:
        raise ValueError("No values provided for averaging.")
    return round(sum(values) / len(values), 1)


def main():
    parser = argparse.ArgumentParser(description="Compute average capital expenditures from scenario text.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    try:
        # Step 1: Extract the three yearly figures (in millions)
        expenditures = extract_capital_expenditures(SCENARIO_TEXT)

        # Step 2: Compute their average
        average_value = compute_average(expenditures)

        # Step 3: Write result to the specified output file
        with open(args.output, "w", encoding="utf-8") as f_out:
            f_out.write(str(average_value))
    except Exception as e:
        # In case of errors, propagate the exception so that test infrastructure can see it.
        print(f"Error while computing answer: {e}", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
