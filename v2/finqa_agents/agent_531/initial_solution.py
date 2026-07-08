import argparse
import re

scenario_text = """
adobe systems incorporated notes to consolidated financial statements ( continued ) we review our goodwill for impairment annually , or more frequently , if facts and circumstances warrant a review .
we completed our annual impairment test in the second quarter of fiscal 2013 .
we elected to use the step 1 quantitative assessment for our three reporting units 2014digital media , digital marketing and print and publishing 2014and determined that there was no impairment of goodwill .
there is no significant risk of material goodwill impairment in any of our reporting units , based upon the results of our annual goodwill impairment test .
we amortize intangible assets with finite lives over their estimated useful lives and review them for impairment whenever an impairment indicator exists .
we continually monitor events and changes in circumstances that could indicate carrying amounts of our long-lived assets , including our intangible assets may not be recoverable .
when such events or changes in circumstances occur , we assess recoverability by determining whether the carrying value of such assets will be recovered through the undiscounted expected future cash flows .
if the future undiscounted cash flows are less than the carrying amount of these assets , we recognize an impairment loss based on any excess of the carrying amount over the fair value of the assets .
we did not recognize any intangible asset impairment charges in fiscal 2013 , 2012 or 2011 .
our intangible assets are amortized over their estimated useful lives of 1 to 14 years .
amortization is based on the pattern in which the economic benefits of the intangible asset will be consumed or on a straight-line basis when the consumption pattern is not apparent .
the weighted average useful lives of our intangible assets were as follows : weighted average useful life ( years ) .

----
Table:

||weighted averageuseful life ( years )|
|-|-|
|purchased technology|6|
|customer contracts and relationships|10|
|trademarks|8|
|acquired rights to use technology|8|
|localization|1|
|other intangibles|3|
----

software development costs capitalization of software development costs for software to be sold , leased , or otherwise marketed begins upon the establishment of technological feasibility , which is generally the completion of a working prototype that has been certified as having no critical bugs and is a release candidate .
"""


def extract_useful_life(text: str, asset_name: str) -> int:
    """Extract the useful life for the given asset from the markdown-like table in text."""
    # Build a regex that matches the row starting with |asset_name|<number>|
    pattern = rf"\|{re.escape(asset_name)}\|([0-9]+)\|"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Useful life for asset '{asset_name}' not found in the scenario text.")
    return int(match.group(1))


def compute_amortization_rate(useful_life_years: int) -> str:
    """Compute the annual amortization rate (percentage) given useful life in years."""
    rate = 100 / useful_life_years
    # Round to one decimal place as in the expected answer format
    return f"{rate:.1f}%"


def main(output_path: str):
    useful_life = extract_useful_life(scenario_text, "purchased technology")
    answer = compute_amortization_rate(useful_life)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)
