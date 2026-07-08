import re, argparse, json, sys

def extract_values(text: str):
    # Regex that captures the dollar amounts for other income increase sentence.
    pattern = re.compile(r"other income increased for the utility from \$\s*([0-9]+(?:\.[0-9]+)?) million in 2005 to \$\s*([0-9]+(?:\.[0-9]+)?) million in 2006", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the required sentence with numeric values.")
    start_val = float(match.group(1))
    end_val = float(match.group(2))
    return start_val, end_val


def compute_percentage_increase(start: float, end: float) -> float:
    return (end - start) / start * 100.0


SCENARIO_TEXT = (
    "e nt e r g y c o r p o r a t i o n a n d s u b s i d i a r i e s 2 0 0 7 n an increase of $ 16 million in fossil operating costs due to the purchase of the attala plant in january 2006 and the perryville plant coming online in july 2005 ; n an increase of $ 12 million related to storm reserves .\n"
    "this increase does not include costs associated with hurricanes katrina and rita ; and n an increase of $ 12 million due to a return to normal expense patterns in 2006 versus the deferral or capitalization of storm costs in 2005 .\n"
    "other operation and maintenance expenses increased for non- utility nuclear from $ 588 million in 2005 to $ 637 million in 2006 primarily due to the timing of refueling outages , increased benefit and insurance costs , and increased nrc fees .\n"
    "taxes other than income taxes taxes other than income taxes increased for the utility from $ 322 million in 2005 to $ 361 million in 2006 primarily due to an increase in city franchise taxes in arkansas due to a change in 2006 in the accounting for city franchise tax revenues as directed by the apsc .\n"
    "the change results in an increase in taxes other than income taxes with a corresponding increase in rider revenue , resulting in no effect on net income .\n"
    "also contributing to the increase was higher franchise tax expense at entergy gulf states , inc .\n"
    "as a result of higher gross revenues in 2006 and a customer refund in 2005 .\n"
    "other income other income increased for the utility from $ 111 million in 2005 to $ 156 million in 2006 primarily due to carrying charges recorded on storm restoration costs .\n"
    "other income increased for non-utility nuclear primarily due to miscellaneous income of $ 27 million ( $ 16.6 million net-of-tax ) resulting from a reduction in the decommissioning liability for a plant as a result of a revised decommissioning cost study and changes in assumptions regarding the timing of when decommissioning of a plant will begin .\n"
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()

    start_val, end_val = extract_values(SCENARIO_TEXT)
    percent_increase = compute_percentage_increase(start_val, end_val)
    # Round to one decimal place to match expected formatting
    formatted_answer = f"{round(percent_increase, 1)}%"

    with open(args.output, 'w') as f:
        f.write(formatted_answer)


if __name__ == '__main__':
    main()
