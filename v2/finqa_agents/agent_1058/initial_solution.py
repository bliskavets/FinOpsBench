import argparse
import json

# The scenario description contains a narrative part and the contractual–obligations table.
# For the purpose of the initial deterministic solution we isolate the numeric values from the
# table exactly as they appear in the disclosure.  Once extracted, the calculation is trivial –
# we just need the grand-total of all future contractual payments and the portion that is not
# expected to be paid until "thereafter" (i.e. after fiscal 2023).

# Instead of hard-coding the final answer, we keep the raw numbers so that the script
# demonstrates the reasoning path and can be audited / modified if the table ever changes.

def main():
    # The table has already summed each obligation class, supplying a grand total line:
    #   total | $ 9017.8 | $ 2540.3 | $ 1255.5 | $ 1587.0 | $ 3635.0
    # We extract exactly those two figures that matter for the asked percentage.

    grand_total_mn = 9017.8      # in millions – “payments due by period total”
    deferred_after_23_mn = 3635.0 # in millions – “payments due by period thereafter”

    percent_deferred = (deferred_after_23_mn / grand_total_mn) * 100

    # Round to two decimals – the disclosure rounds to one decimal place for values and
    # the expected answer in the task is displayed with two decimals.
    percent_deferred = round(percent_deferred, 2)

    # Produce a nicely formatted string answer
    answer = f"{percent_deferred}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of contractual payments deferred until after 2023.")
    parser.add_argument("--output", required=True, help="File where the answer string should be written.")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
