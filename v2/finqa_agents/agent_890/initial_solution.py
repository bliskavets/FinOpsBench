import argparse
import re

SCENARIO = """
$ 25.7 million in cash , including $ 4.2 million in taxes and 1373609 of hep 2019s common units having a fair value of $ 53.5 million .
roadrunner / beeson pipelines transaction also on december 1 , 2009 , hep acquired our two newly constructed pipelines for $ 46.5 million , consisting of a 65- mile , 16-inch crude oil pipeline ( the 201croadrunner pipeline 201d ) that connects our navajo refinery lovington facility to a terminus of centurion pipeline l.p . 2019s pipeline extending between west texas and cushing , oklahoma and a 37- mile , 8-inch crude oil pipeline that connects hep 2019s new mexico crude oil gathering system to our navajo refinery lovington facility ( the 201cbeeson pipeline 201d ) .
tulsa west loading racks transaction on august 1 , 2009 , hep acquired from us , certain truck and rail loading/unloading facilities located at our tulsa west facility for $ 17.5 million .

lovington-artesia pipeline transaction on june 1 , 2009 , hep acquired our newly constructed , 16-inch intermediate pipeline for $ 34.2 million that runs 65 miles from our navajo refinery 2019s crude oil distillation and vacuum facilities in lovington , new mexico to its petroleum refinery located in artesia , new mexico .
slc pipeline joint venture interest on march 1 , 2009 , hep acquired a 25% ( 25 % ) joint venture interest in the slc pipeline , a new 95-mile intrastate pipeline system jointly owned with plains .

rio grande pipeline sale on december 1 , 2009 , hep sold its 70% ( 70 % ) interest in rio grande pipeline company ( 201crio grande 201d ) to a subsidiary of enterprise products partners lp for $ 35 million .
results of operations of rio grande are presented in discontinued operations .
in accounting for this sale , hep recorded a gain of $ 14.5 million and a receivable of $ 2.2 million representing its final distribution from rio grande .
The recorded net asset balance of rio grande at december 1 , 2009 , was $ 22.7 million , consisting of cash of $ 3.1 million , $ 29.9 million in properties and equipment , net and $ 10.3 million in equity , representing bp , plc 2019s 30% ( 30 % ) noncontrolling interest .
"""


def extract_numbers(text: str):
    """Extract required numbers from the scenario description."""
    # Fair value of the common units (in million USD)
    fair_value_match = re.search(r"fair value of \$\s*([0-9]+(?:\.[0-9]+)?)\s+million", text)
    if not fair_value_match:
        raise ValueError("Could not find fair value of the units in the text.")
    fair_value_million = float(fair_value_match.group(1))

    # Number of common units
    unit_match = re.search(r"([0-9,]+)\s+of hep 2019s common units", text)
    if not unit_match:
        raise ValueError("Could not find the number of units in the text.")
    unit_count = int(unit_match.group(1).replace(",", ""))

    # Properties and equipment amount (in million USD)
    props_match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s+million in properties and equipment", text)
    if not props_match:
        raise ValueError("Could not find the properties and equipment value in the text.")
    props_million = float(props_match.group(1))

    return fair_value_million, unit_count, props_million


def calculate_per_unit_value(fair_value_million: float, props_million: float, unit_count: int) -> float:
    """Calculate the per-unit value (USD) rounding to two decimals.

    According to the context, the value attributable to the units is the fair
    value of the units less the amount assigned to properties & equipment.
    """
    total_value_usd = (fair_value_million - props_million) * 1_000_000
    per_unit_value = total_value_usd / unit_count
    return round(per_unit_value, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute per-unit value of HEP common units.")
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer.")
    args = parser.parse_args()

    fair_value_m, units, props_m = extract_numbers(SCENARIO)
    per_unit = calculate_per_unit_value(fair_value_m, props_m, units)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(f"{per_unit}")


if __name__ == "__main__":
    main()