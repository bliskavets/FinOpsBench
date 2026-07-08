import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents dependency ------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel      # type: ignore
    from smolagents.tools import tool as make_tool # type: ignore
except ImportError as exc:  # pragma: no cover – expected in eval environment
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our curated toolset for the Devon Energy problem)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – import after smolagents check
    list_all_areas,
    list_areas_by_region,
    list_available_products,
    get_product_description,
    find_areas_with_product_for_year,
    get_forecast_volume,
    get_total_volume_for_product_year,
    get_snapshot_id,
    get_reserve_percentage,
    get_reserve_percentage_direct,
    list_high_production_areas,
    get_region_total,
)

# ---------------------------------------------------------------------------
# Wrap each underlying function in a `smolagents` Tool -----------------------
# ---------------------------------------------------------------------------

@make_tool
def list_all_areas_tool() -> List[str]:
    """Return every geographic area stored in the database.

    Returns:
        list[str]: A list containing all geographic area names.
    """
    return list_all_areas()


@make_tool
def list_areas_by_region_tool(region: str) -> List[str]:
    """Return area names that belong to the provided high-level region code.

    Args:
        region (str): Abbreviation of the region – e.g. "US", "CA", "INTL".

    Returns:
        list[str]: Sorted list of area names that fall under *region*.
    """
    return list_areas_by_region(region)


@make_tool
def list_available_products_tool() -> List[str]:
    """Return all product codes present in the database.

    Returns:
        list[str]: Product codes such as "oil", "gas", "ngl".
    """
    return list_available_products()


@make_tool
def get_product_description_tool(product_code: str) -> str:
    """Return a human-readable description of *product_code*.

    Args:
        product_code (str): The short code identifying a product (e.g. "oil").

    Returns:
        str: A descriptive string for the chosen product.
    """
    return get_product_description(product_code)


@make_tool
def find_areas_with_product_for_year_tool(product_code: str, year: int) -> List[str]:
    """List areas that have a production forecast entry for *product_code* and *year*.

    Args:
        product_code (str): Product code to filter on – e.g. "oil".
        year (int): Four-digit calendar year.

    Returns:
        list[str]: Area names that contain a matching forecast row.
    """
    return find_areas_with_product_for_year(product_code, year)


@make_tool
def get_forecast_volume_tool(area_name: str, product_code: str, year: int) -> float:
    """Return the forecast volume for the specified combination.

    Args:
        area_name (str): Area name, exactly as stored in the DB.
        product_code (str): Product code (e.g. "oil").
        year (int): Four-digit calendar year, e.g. 2005.

    Returns:
        float: Forecast volume (unit depends on product; for oil it is mmbbls).
    """
    return get_forecast_volume(area_name, product_code, year)


@make_tool
def get_total_volume_for_product_year_tool(product_code: str, year: int) -> float:
    """Return total forecast volume across **all** areas for the given parameters.

    Args:
        product_code (str): Product code such as "oil".
        year (int): Calendar year (e.g. 2005).

    Returns:
        float: Aggregate volume across all areas.
    """
    return get_total_volume_for_product_year(product_code, year)


@make_tool
def get_snapshot_id_tool(as_of_date: str) -> int:
    """Return the internal snapshot identifier for *as_of_date*.

    Args:
        as_of_date (str): ISO-formatted date string, e.g. "2004-12-31".

    Returns:
        int: Numeric snapshot identifier.
    """
    return get_snapshot_id(as_of_date)


@make_tool
def get_reserve_percentage_tool(snapshot_id: int, reserve_type: str) -> float:
    """Within *snapshot_id*, return the percentage for *reserve_type*.

    Args:
        snapshot_id (int): Identifier obtained from `get_snapshot_id`.
        reserve_type (str): Reserve classification – e.g. "proved".

    Returns:
        float: Percentage value between 0 and 100.
    """
    return get_reserve_percentage(snapshot_id, reserve_type)


@make_tool
def get_reserve_percentage_direct_tool(reserve_type: str, *, as_of_date: str) -> float:
    """Convenience helper combining snapshot lookup and percentage fetch.

    Args:
        reserve_type (str): Reserve category (e.g. "proved").
        as_of_date (str): ISO date string such as "2004-12-31".

    Returns:
        float: Percentage representing the share of *reserve_type*.
    """
    return get_reserve_percentage_direct(reserve_type, as_of_date=as_of_date)


@make_tool
def list_high_production_areas_tool(threshold: float, product_code: str, year: int) -> List[str]:
    """Return areas whose forecast volume exceeds *threshold* for a given product/year.

    Args:
        threshold (float): Minimum volume to qualify.
        product_code (str): Product code.
        year (int): Calendar year of interest.

    Returns:
        list[str]: Area names exceeding the threshold.
    """
    return list_high_production_areas(threshold, product_code, year)


@make_tool
def get_region_total_tool(region: str, product_code: str, year: int) -> float:
    """Return aggregate forecast volume for a region / product / year combination.

    Args:
        region (str): Region code such as "US", "CA", "INTL".
        product_code (str): Product code (e.g. "oil").
        year (int): Four-digit year.

    Returns:
        float: Total forecast volume for the specified slice.
    """
    return get_region_total(region, product_code, year)


# All Tool objects exposed to the agent --------------------------------------
ALL_TOOLS: List[Tool] = [
    list_all_areas_tool,
    list_areas_by_region_tool,
    list_available_products_tool,
    get_product_description_tool,
    find_areas_with_product_for_year_tool,
    get_forecast_volume_tool,
    get_total_volume_for_product_year_tool,
    get_snapshot_id_tool,
    get_reserve_percentage_tool,
    get_reserve_percentage_direct_tool,
    list_high_production_areas_tool,
    get_region_total_tool,
]


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent ---------------------------------------
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent instance.

    Args:
        model_name (str): Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key or equivalent.
        api_base (Optional[str]): Alternate base URL for the API (optional).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – executed in evaluation
    parser = argparse.ArgumentParser(description="Run the Devon-Energy QA agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning path")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -----------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent ---------------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # Write the final answer – must be plain integer string -----------------------------------
    final_answer_str: str = str(result.output).strip()
    Path(args.output).write_text(final_answer_str)

    # Persist verbose trace -------------------------------------------------------------------
    verbose_messages = []
    for msg in result.messages:
        try:
            verbose_messages.append(msg.model_dump())  # type: ignore[attr-defined]
        except Exception:
            verbose_messages.append(str(msg))

    verbose_payload = {
        "final_answer": final_answer_str,
        "messages": verbose_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()