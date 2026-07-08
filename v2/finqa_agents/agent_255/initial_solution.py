import re
import argparse

def extract_value(pattern: str, text: str) -> float:
    """Extract the numeric value that appears in 2012 column for the row that matches the pattern"""
    for line in text.splitlines():
        # remove leading/trailing spaces
        stripped = line.strip().lower()
        if stripped.startswith('|') and stripped.count('|') >= 3:
            # split by '|' and strip inner parts
            parts = [p.strip() for p in stripped.split('|')[1:-1]]  # ignore first empty and last empty after split
            if len(parts) >= 3 and pattern == parts[0].lower():
                # parts[1] is 2012 column
                value_txt = parts[1]
                # remove $ , ( ) and spaces
                value_clean = re.sub(r'[^0-9.\-]', '', value_txt)
                if value_clean:
                    return float(value_clean)
    raise ValueError(f"Pattern {pattern} not found")

def compute_percentage(ep_revenue: float, total_revenue: float) -> str:
    percentage = round((ep_revenue / total_revenue) * 100, 1)
    # format with one decimal place and percentage sign as in the expected answer
    return f"{percentage}%"


def main(output_path: str):
    scenario = """
key operating and financial activities significant operating and financial activities during 2012 include : 2022 net proved reserve additions for the e&p and osm segments combined of 389 mmboe , for a 226 percent reserve replacement 2022 increased proved liquid hydrocarbon and synthetic crude oil reserves by 316 mmbbls , for a reserve replacement of 268 percent for these commodities 2022 recorded more than 95 percent average operational availability for operated e&p assets 2022 increased e&p net sales volumes , excluding libya , by 8 percent 2022 eagle ford shale average net sales volumes of 65 mboed for december 2012 , a fourfold increase over december 2011 2022 bakken shale average net sales volumes of 29 mboed , a 71 percent increase over last year 2022 resumed sales from libya and reached pre-conflict production levels 2022 international liquid hydrocarbon sales volumes , for which average realizations have exceeded wti , were 62 percent of net e&p liquid hydrocarbon sales 2022 closed $ 1 billion of acquisitions in the core of the eagle ford shale 2022 assumed operatorship of the vilje field located offshore norway 2022 signed agreements for new exploration positions in e.g. , gabon , kenya and ethiopia 2022 issued $ 1 billion of 3-year senior notes at 0.9 percent interest and $ 1 billion of 10-year senior notes at 2.8 percent interest some significant 2013 activities through february 22 , 2013 include : 2022 closed sale of our alaska assets in january 2013 2022 closed sale of our interest in the neptune gas plant in february 2013 consolidated results of operations : 2012 compared to 2011 consolidated income before income taxes was 38 percent higher in 2012 than consolidated income from continuing operations before income taxes were in 2011 , largely due to higher liquid hydrocarbon sales volumes in our e&p segment , partially offset by lower earnings from our osm and ig segments .
revenues are summarized in the following table: .

----
Table:

|( in millions )|2012|2011|
|-|-|-|
|e&p|$ 14084|$ 13029|
|osm|1552|1588|
|ig|2014|93|
|segment revenues|15636|14710|
|elimination of intersegment revenues|2014|-47 ( 47 )|
|unrealized gain on crude oil derivative instruments|52|2014|
|total revenues|$ 15688|$ 14663|
----
"""
    ep_2012 = extract_value('e&p', scenario)
    total_2012 = extract_value('total revenues', scenario)
    answer = compute_percentage(ep_2012, total_2012)
    # write to output file
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
