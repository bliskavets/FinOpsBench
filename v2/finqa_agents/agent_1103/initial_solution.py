import argparse
import re
import sys

SCENARIO = """
operating profit for the segment increased 10% ( 10 % ) in 2009 compared to 2008 .
the growth in operating profit primarily was due to increases in air mobility and other aeronautics programs .
the $ 70 million increase in air mobility 2019s operating profit primarily was due to the higher volume on c-130j deliveries and c-130 support programs .
in other aeronautics programs , operating profit increased $ 120 million , which mainly was attributable to improved performance in sustainment activities and higher volume on p-3 programs .
additionally , the increase in operating profit included the favorable restructuring of a p-3 modification contract in 2009 .
combat aircraft 2019s operating profit decreased $ 22 million during the year primarily due to a reduction in the level of favorable performance adjustments on f-16 programs in 2009 compared to 2008 and lower volume on other combat aircraft programs .
these decreases more than offset increased operating profit resulting from higher volume and improved performance on the f-35 program and an increase in the level of favorable performance adjustments on the f-22 program in 2009 compared to 2008 .
the remaining change in operating profit is attributable to a decrease in other income , net , between the comparable periods .
backlog increased in 2010 compared to 2009 mainly due to orders exceeding sales on the c-130j , f-35 and c-5 programs , which partially were offset by higher sales volume compared to new orders on the f-22 program in 2010 .
backlog decreased in 2009 compared to 2008 mainly due to sales exceeding orders on the f-22 and f-35 programs , which partially were offset by orders exceeding sales on the c-130j and c-5 programs .
we expect aeronautics will have sales growth in the upper single digit percentage range for 2011 as compared to 2010 .
this increase primarily is driven by growth on f-35 low rate initial production ( lrip ) contracts , c-130j and c-5 rerp programs that will more than offset a decline on the f-22 program .
operating profit is projected to increase at a mid single digit percentage rate above 2010 levels , resulting in a decline in operating margins between the years .
similar to the relationship of operating margins from 2009 to 2010 discussed above , the expected operating margin decrease from 2010 to 2011 reflects the trend of aeronautics performing more development and initial production work on the f-35 program and is performing less work on more mature programs such as the f-22 and f-16 , even though sales are expected to increase in 2011 relative to 2010 .
electronic systems our electronic systems business segment manages complex programs and designs , develops , produces , and integrates hardware and software solutions to ensure the mission readiness of armed forces and government agencies worldwide .
the segment 2019s three lines of business are mission systems & sensors ( ms2 ) , missiles & fire control ( m&fc ) , and global training & logistics ( gt&l ) .
with such a broad portfolio of programs to provide products and services , many of its activities involve a combination of both development and production contracts with varying delivery schedules .
some of its more significant programs , including the thaad system , the aegis weapon system , and the littoral combat ship program , demonstrate the diverse products and services electronic systems provides .
electronic systems 2019 operating results included the following : ( in millions ) 2010 2009 2008 .

----
Table:

|( in millions )|2010|2009|2008|
|-|-|-|-|
|net sales|$ 14363|$ 13532|$ 12803|
|operating profit|1712|1660|1583|
|operating margin|11.9% ( 11.9 % )|12.3% ( 12.3 % )|12.4% ( 12.4 % )|
|backlog at year-end|23200|23100|23500|
----

net sales for electronic systems increased by 6% ( 6 % ) in 2010 compared to 2009 .
sales increased in all three lines of business during the year .
... (scenario continues) ...
"""

def extract_row_numbers(row_name: str):
    """Extracts the numeric values (as integers) for 2010, 2009, 2008 from the markdown table."""
    # Build a regex that captures three cells after the row name
    pattern = rf"\|{row_name}\|([^|]*)\|([^|]*)\|([^|]*)\|"
    match = re.search(pattern, SCENARIO, re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in scenario description")
    # The captured groups correspond to 2010, 2009, 2008 respectively
    numbers = []
    for grp in match.groups():
        # Remove everything except digits
        num_str = re.sub(r"[^0-9]", "", grp)
        if num_str == "":
            raise ValueError(f"Could not extract number from cell: '{grp}'")
        numbers.append(int(num_str))
    return numbers  # [2010, 2009, 2008]


def compute_operating_expenses_2009():
    # Extract net sales and operating profit rows
    net_sales = extract_row_numbers("net sales")[1]  # index 1 corresponds to 2009
    operating_profit = extract_row_numbers("operating profit")[1]
    operating_expenses = net_sales - operating_profit
    return operating_expenses


def main():
    parser = argparse.ArgumentParser(description="Compute total operating expenses in 2009 for the given scenario.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    result = compute_operating_expenses_2009()

    # Write result as a plain integer string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
