import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – *smolagents*                                       
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _smol_tool
except ImportError as exc:  # pragma: no cover – the eval environment installs it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n\n    pip install smolagents\n\n    before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic – import **real** helper functions           
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_product_category_id,
    get_region_id,
    get_global_metric_millions,
    get_regional_sales_billion,
    convert_billions_to_millions,
    calculate_percentage,
    list_available_product_categories,
    list_regions,
    get_random_metric_value,
)

###############################################################################
# Wrapper functions exposed as LLM-callable *tools*                           #
#                                                                             #
# The `@tool` decorator from *smolagents* introspects the signature and        #
# docstring to build the JSON schema sent to the LLM.  Therefore EVERY tool   #
# must have proper **type hints**, including the *return* type.               #
###############################################################################


@_smol_tool
def get_product_category_id_tool(category_name: str) -> int:
    """Return the numeric identifier of a product category.

    Args:
        category_name: Human-readable name of the category (e.g. "Printing Papers").

    Returns:
        The surrogate key (integer) used inside the database for this category.
    """
    return get_product_category_id(category_name)


@_smol_tool
def get_region_id_tool(region_name: str) -> int:
    """Return the numeric identifier of a geographical region.

    Args:
        region_name: Region name such as "North America" or "Brazil".

    Returns:
        Integer ID of the region.
    """
    return get_region_id(region_name)


@_smol_tool
def get_global_metric_millions_tool(product_category_id: int, year: int, metric_name: str) -> float:
    """Fetch a *global* financial metric expressed in millions USD.

    Args:
        product_category_id: Surrogate key of the product category.
        year: Fiscal year (e.g. 2014).
        metric_name: Metric label (case-insensitive) such as "sales".

    Returns:
        The metric value in millions of U.S. dollars.
    """
    return get_global_metric_millions(product_category_id, year, metric_name)


@_smol_tool
def get_regional_sales_billion_tool(region_id: int, product_category_id: int, year: int) -> float:
    """Return the *regional* sales figure stored in **billions** USD.

    Args:
        region_id: Surrogate key of the region.
        product_category_id: Surrogate key of the product category.
        year: Fiscal year of interest.

    Returns:
        Sales amount in billions of U.S. dollars.
    """
    return get_regional_sales_billion(region_id, product_category_id, year)


@_smol_tool
def convert_billions_to_millions_tool(amount_billion: float) -> float:
    """Convert an amount from billions to millions of U.S. dollars.

    Args:
        amount_billion: Monetary value expressed in billions USD.

    Returns:
        Same value expressed in millions USD.
    """
    return convert_billions_to_millions(amount_billion)


@_smol_tool
def calculate_percentage_tool(part: float, whole: float) -> int:
    """Compute the rounded integer percentage of *part* relative to *whole*.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.

    Returns:
        round(100 * part / whole).
    """
    return calculate_percentage(part, whole)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – NOT required for the optimal solution  
# ---------------------------------------------------------------------------


@_smol_tool
def list_available_product_categories_tool() -> List[str]:
    """List every product category found in the database.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_available_product_categories()


@_smol_tool
def list_regions_tool() -> List[str]:
    """Return the list of region names known to the database.

    Returns:
        A list of geographical region names.
    """
    return list_regions()


@_smol_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, float]:
    """Return **one random** (metric_name, value_millions) pair for the year.

    This is a *decoy* tool that is NOT required to answer the evaluation
    question. It merely increases the branching factor of the search space.

    Args:
        year: Fiscal year for which a random metric should be returned.

    Returns:
        A tuple ``(metric_name, value_millions)``.
    """
    return get_random_metric_value(year)


###############################################################################
# Helper – build a `ToolCallingAgent` wired to the above tools                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ToolCallingAgent."""

    tools = [
        get_product_category_id_tool,
        get_region_id_tool,
        get_global_metric_millions_tool,
        get_regional_sales_billion_tool,
        convert_billions_to_millions_tool,
        calculate_percentage_tool,
        # noise
        list_available_product_categories_tool,
        list_regions_tool,
        get_random_metric_value_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist plain answer & verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()