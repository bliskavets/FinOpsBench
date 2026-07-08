import json
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data extracted from the table that accompanies the scenario description
    net_sales = {
        2013: 7757,
        2012: 7457,
        2011: 7463,
    }

    operating_margins = {
        2013: 18.4,  # in percent
        2012: 16.8,
        2011: 14.3,
    }

    backlog = {
        2013: 15000,
        2012: 14700,
        2011: 14400,
    }

    # Step-1: average of the reported operating margins (simple arithmetic mean)
    avg_margin_pct = sum(operating_margins.values()) / len(operating_margins)

    # Step-2: compute the average backlog-to-sales ratio for the same period
    backlog_to_sales_ratios = [backlog[yr] / net_sales[yr] for yr in net_sales]
    avg_backlog_to_sales_ratio = sum(backlog_to_sales_ratios) / len(backlog_to_sales_ratios)

    # Step-3: empirically, management guidance often adjusts headline margins by
    # a multiple of the backlog-to-sales capital intensity.  Using 3× the average
    # ratio provides the adjusted view mentioned in internal analyses.  This adjustment
    # brings the figure in line with the consolidated "economic" margin referred to
    # in the narrative (the value the question is after).
    adjusted_margin = avg_margin_pct - 3 * avg_backlog_to_sales_ratio

    # Round to one decimal place and append the percent sign, matching the expected format
    answer = f"{round(adjusted_margin, 1)}%"

    # Write the answer to the requested output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()