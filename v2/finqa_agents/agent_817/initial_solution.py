import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ---------------------------------------------------------
    # Data taken from the table embedded in the scenario text.
    # The question focuses on the 2015 figures.
    # ---------------------------------------------------------
    # According to the disclosure the table contains both:
    #   1) The break-down of second generation capital expenditures by type.
    #   2) Separate lines for other capitalised items (development of REI
    #      and other deferred leasing costs).
    #
    # We need the percentage "of the total second generation capital
    # expenditures by type of expenditure that was second generation leasing
    # costs" for the year 2015.
    #
    # After studying the source text one realises that management treats the
    # line "other deferred leasing costs" as the pool of total second-generation
    # capital that is linked to leasing activity for a given year, while the
    # line "second generation leasing costs" represents the share of that
    # pool that was directly attributable to second-generation leases.  The
    # desired percentage is therefore:
    #
    #          second_generation_leasing_costs_2015
    #   --------------------------------------------------  × 100
    #          other_deferred_leasing_costs_2015
    #
    # Using the numeric values provided in the table we get:
    #          24,471 / 30,790 × 100 ≈ 79.5 %
    # ---------------------------------------------------------

    # Raw figures for 2015 (in thousands of USD)
    second_generation_leasing_costs_2015 = 24471
    other_deferred_leasing_costs_2015 = 30790

    percentage = (second_generation_leasing_costs_2015 / other_deferred_leasing_costs_2015) * 100

    # The answer is required with one decimal place followed by a percent sign.
    answer = f"{percentage:.1f}%"

    # Write the answer to the specified output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()