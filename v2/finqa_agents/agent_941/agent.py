import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – provided by the evaluation harness environment.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _mk_tool
except ImportError as exc:  # pragma: no cover – the package must be present in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions imported from the *augmented* tools layer.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_products_by_category,
    find_product_ids_by_keyword,
    get_measurement_unit_for_product,
    get_yearly_volume,
    compute_difference,
    extract_fractional_component,
    get_random_yearly_volume,  # distractor – still exposed so agents may wander
)

###############################################################################
# smolagents requires that every exposed tool has a fully-documented docstring
# (Args / Returns) so it can auto-generate a JSON schema.  Each wrapper below
# therefore provides explicit parameter documentation.
###############################################################################


@_mk_tool
def list_products_by_category_tool(category: str) -> List[Tuple[int, str]]:
    """Return products that belong to the specified business *category*.

    Args:
        category: The business category filter (case-insensitive), e.g. "Packaging".

    Returns:
        A list of ``(product_id, product_name)`` pairs for matching products.
    """
    return list_products_by_category(category)


@_mk_tool
def find_product_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Locate product IDs whose *product_name* contains the given *keyword*.

    Args:
        keyword: Case-insensitive substring to search for within product names.

    Returns:
        A list of ``product_id`` integers whose names include the keyword. If
        no products match, an empty list is returned.
    """
    return find_product_ids_by_keyword(keyword)


@_mk_tool
def get_measurement_unit_for_product_tool(product_id: int) -> Optional[str]:
    """Return the textual measurement unit used to report volumes for *product_id*.

    Args:
        product_id: Identifier of the product whose measurement unit is desired.

    Returns:
        The unit name (e.g. "billion square feet") or ``None`` if the product
        has no associated volume records.
    """
    return get_measurement_unit_for_product(product_id)


@_mk_tool
def get_yearly_volume_tool(product_id: int, year: int) -> Optional[float]:
    """Return the reported volume for a given product and fiscal year.

    Args:
        product_id: Identifier of the product.
        year: Four-digit fiscal year (e.g. 2004).

    Returns:
        The volume value as a ``float`` or ``None`` if the (product, year)
        combination is not present in the database.
    """
    return get_yearly_volume(product_id, year)


@_mk_tool
def compute_difference_tool(value_a: float, value_b: float, decimal_places: int = 2) -> float:
    """Compute ``|value_a − value_b|`` rounded to *decimal_places*.

    Args:
        value_a: First numeric value.
        value_b: Second numeric value.
        decimal_places: Number of digits after the decimal point to keep.

    Returns:
        The absolute difference between the two inputs, rounded accordingly.
    """
    return compute_difference(value_a, value_b, decimal_places=decimal_places)


@_mk_tool
def extract_fractional_component_tool(number: float, decimal_places: int = 1) -> float:
    """Extract only the fractional part of *number*.

    Args:
        number: Numeric value, e.g. 1.8.
        decimal_places: Precision for the returned fractional component.

    Returns:
        The fractional component (e.g. 0.8) rounded to the requested precision.
    """
    return extract_fractional_component(number, decimal_places=decimal_places)


@_mk_tool
def get_random_yearly_volume_tool(product_id: int) -> Optional[float]:
    """Return a *random* yearly volume for the given product (diagnostic / distractor).

    Args:
        product_id: Identifier of the product selected for randomness.

    Returns:
        A randomly chosen volume value or ``None`` if the product has no volume
        records.  This tool is *not* required for the optimal plan and exists
        primarily to increase the search space for less-robust agents.
    """
    return get_random_yearly_volume(product_id)


###############################################################################
# Helper – assemble a ToolCallingAgent wired with all exposed tools.
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ready-to-use *ToolCallingAgent* instance.

    Args:
        model_name: Identifier of the chat-model (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the underlying model provider.
        api_base:   Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` ready to handle prompts.
    """

    tools = [
        list_products_by_category_tool,
        find_product_ids_by_keyword_tool,
        get_measurement_unit_for_product_tool,
        get_yearly_volume_tool,
        compute_difference_tool,
        extract_fractional_component_tool,
        get_random_yearly_volume_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep stdout clean; full trace captured separately
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI front-end expected by the evaluation harness.
###############################################################################

def main() -> None:  # noqa: D401 – imperative CLI entry-point
    parser = argparse.ArgumentParser(description="Run the LLM-powered QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env override if unset)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="Write the agent's *final answer* here")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Write a JSON blob with reasoning & tool-call history here",
    )

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt.
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Run the agent.
    # ------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs.
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()