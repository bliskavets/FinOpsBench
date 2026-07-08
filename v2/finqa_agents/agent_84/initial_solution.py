import re
import argparse

def extract_sales(description: str, company: str) -> float:
    """Extract the sales number for a given company from the description."""
    # prepare a generic regex that captures numbers next to the company name and the word sales
    pattern = rf"{company}[^\.]*?sales[^$]*?\$\s*([0-9]+)"
    match = re.search(pattern, description, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Sales figure for {company} not found.")
    return float(match.group(1))


def calculate_percentage_bigger(firth_sales: float, tital_sales: float) -> str:
    """Return how much bigger Firth Rixson sales are compared with Tital as a percentage string."""
    percentage = (firth_sales / tital_sales - 1) * 100
    # remove any insignificant decimal part by converting to int if whole number
    if percentage.is_integer():
        percentage = int(percentage)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage difference between Firth Rixson and Tital sales in 2014.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario description provided
    description = (
        "december 31 , 2018 .\n"
        "alcoa corporation will supply all required raw materials to arconic and arconic will process the raw materials into finished can sheet coils ready for shipment to the end customer .\n"
        "tolling revenue for the two months ended december 31 , 2016 was approximately $ 37 million .\n"
        "in 2017 , demand in the automotive end market is expected to continue to grow due to the growing demand for innovative products and aluminum-intensive vehicles .\n"
        "demand from the commercial airframe end market is expected to be flat in 2017 as the ramp up of new programs is offset by customer destocking and lower build rates for aluminum intensive wide-body programs .\n"
        "sales to the packaging market are expected to decline due to continuing pricing pressure within this market and the ramp-down of the north american packaging operations .\n"
        "net productivity improvements are anticipated to continue .\n"
        "engineered products and solutions .\n"
        "the engineered products and solutions segment produces products that are used primarily in the aerospace ( commercial and defense ) , commercial transportation , and power generation end markets .\n"
        "such products include fastening systems ( titanium , steel , and nickel superalloys ) and seamless rolled rings ( mostly nickel superalloys ) ; investment castings ( nickel superalloys , titanium , and aluminum ) , including airfoils and forged jet engine components ( e.g. , jet engine disks ) , and extruded , machined and formed aircraft parts ( titanium and aluminum ) , all of which are sold directly to customers and through distributors .\n"
        "more than 75% ( 75 % ) of the third-party sales in this segment are from the aerospace end market .\n"
        "a small part of this segment also produces various forged , extruded , and machined metal products ( titanium , aluminum and steel ) for the oil and gas , industrial products , automotive , and land and sea defense end markets .\n"
        "seasonal decreases in sales are generally experienced in the third quarter of the year due to the european summer slowdown across all end markets .\n"
        "generally , the sales and costs and expenses of this segment are transacted in the local currency of the respective operations , which are mostly the u.s .\n"
        "dollar , british pound and the euro .\n"
        "in july 2015 , arconic completed the acquisition of rti , a global supplier of titanium and specialty metal products and services for the commercial aerospace , defense , energy , and medical device end markets .\n"
        "the purpose of the acquisition was to expand arconic 2019s range of titanium offerings and add advanced technologies and materials , primarily related to the aerospace end market .\n"
        "in 2014 , rti generated net sales of $ 794 and had approximately 2600 employees .\n"
        "the operating results and assets and liabilities of rti have been included within the engineered products and solutions segment since the date of acquisition .\n"
        "in march 2015 , arconic completed the acquisition of tital , a privately held aerospace castings company with approximately 650 employees based in germany .\n"
        "tital produces aluminum and titanium investment casting products for the aerospace and defense end markets .\n"
        "in 2014 , tital generated sales of approximately $ 100 .\n"
        "the purpose of the acquisition was to capture increasing demand for advanced jet engine components made of titanium , establish titanium- casting capabilities in europe , and expand existing aluminum casting capacity .\n"
        "the operating results and assets and liabilities of tital have been included within the engineered products and solutions segment since the date of acquisition .\n"
        "in november 2014 , arconic completed the acquisition of firth rixson , a global leader in aerospace jet engine components .\n"
        "firth rixson manufactures rings , forgings , and metal products for the aerospace end market , as well as other markets requiring highly-engineered material applications .\n"
        "the purpose of the acquisition was to strengthen arconic 2019s aerospace business and position the company to capture additional aerospace growth with a broader range of high-growth , value-add jet engine components .\n"
        "firth rixson generated sales of approximately $ 970 in 2014 and had 13 operating facilities in the united states , united kingdom , europe , and asia employing approximately 2400 people combined .\n"
        "the operating results and assets and liabilities of firth rixson have been included within the engineered products and solutions segment since the date of acquisition. ."
    )

    firth_sales = extract_sales(description, "firth rixson")
    tital_sales = extract_sales(description, "tital")

    answer = calculate_percentage_bigger(firth_sales, tital_sales)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))

if __name__ == "__main__":
    main()