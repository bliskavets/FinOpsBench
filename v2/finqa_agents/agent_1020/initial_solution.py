import argparse

def main(output_path: str):
    """Compute 2012 tax-related assets as a percentage of total current assets and prepaids.
    Data are taken from the provided table in the scenario description.
    """
    # Values extracted from the disclosed table (amounts are in thousands of USD)
    prepaid_income_tax_2012 = 57_665
    vat_and_other_tax_receivables_2012 = 22_443
    # Balance for the subtotal "prepaid and other current assets" as of 2012
    total_prepaid_and_other_current_assets_2012 = 222_851

    # Calculate tax-related assets (prepaid income taxes + VAT & other tax receivables)
    tax_related_assets_2012 = prepaid_income_tax_2012 + vat_and_other_tax_receivables_2012

    # Calculate percentage
    percentage = (tax_related_assets_2012 / total_prepaid_and_other_current_assets_2012) * 100
    # We need the figure in whole percent as presented in the answer (round to nearest whole number)
    percentage_whole = round(percentage)

    answer = f"{percentage_whole}%"

    # Write the answer to the specified output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer for the financial scenario question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
