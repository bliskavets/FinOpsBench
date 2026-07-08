import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# smolagents (light-weight agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – handled by evaluation harness
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n            `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolset) – imported from our code
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_entities_by_category,
    get_price,
    get_dividend,
    list_index_components,
    calculate_percentage_decrease,
    absolute_difference,
    format_percentage,
)

###############################################################################
#                              TOOL WRAPPERS                                 #
###############################################################################
# smolagents needs each callable to expose a machine-readable JSON schema so   #
# that the LLM can perform structured function calls. The library derives the  #
# schema from the *docstring*, therefore every argument **must** be described  #
# explicitly. If an argument is undocumented the generation will fail – which  #
# is exactly the error we just fixed.                                          #
###############################################################################


@_tool
def list_entities_by_category_tool(category: str) -> List[str]:
    """Return the names of all entities that belong to a given *category*.

    Args:
        category (str): The category to filter for (e.g., ``"index"`` or ``"company"``).

    Returns:
        List[str]: A list of entity names that match the specified category.
    """

    return list_entities_by_category(category)


@_tool
def get_price_tool(entity_name: str, year: int) -> float:
    """Get the end-of-year value (USD) for *entity_name* at *year*.

    Args:
        entity_name (str): The entity whose price you need (case-insensitive).
        year (int): Four-digit year (e.g., ``2017``).

    Returns:
        float: The recorded price/value in USD.
    """

    return get_price(entity_name, year)


@_tool  # distractor (not required for the optimal reasoning path)
def get_dividend_tool(entity_name: str, year: int) -> float:
    """Return the dividend (USD) paid by *entity_name* during *year*.

    This is a *distractor* tool – it is realistic domain information but not
    needed to compute the requested answer.

    Args:
        entity_name (str): The entity in question.
        year (int): Fiscal year.

    Returns:
        float: Dividend amount in USD.
    """

    return get_dividend(entity_name, year)


@_tool  # distractor
def list_index_components_tool(index_name: str) -> List[str]:
    """List the component companies that comprise *index_name*.

    Args:
        index_name (str): The index whose constituents you want to retrieve.

    Returns:
        List[str]: A list of company names that are part of the index.
    """

    return list_index_components(index_name)


@_tool
def calculate_percentage_decrease_tool(initial_value: float, final_value: float) -> float:
    """Compute the percentage decrease from *initial_value* to *final_value*.

    The formula used is ``((initial − final) / initial) × 100``.

    Args:
        initial_value (float): The starting value.
        final_value (float): The ending value.

    Returns:
        float: The percentage decrease, expressed as a positive number.
    """

    return calculate_percentage_decrease(initial_value, final_value)


@_tool
def absolute_difference_tool(val1: float, val2: float) -> float:
    """Return the absolute difference ``|val1 − val2|``.

    Args:
        val1 (float): First numeric value.
        val2 (float): Second numeric value.

    Returns:
        float: The absolute difference between the two inputs.
    """

    return absolute_difference(val1, val2)


@_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with ``decimals`` decimal places.

    Args:
        value (float): The numeric value to format.
        decimals (int, optional): Number of decimals to keep. Defaults to ``1``.

    Returns:
        str: The formatted percentage string, e.g., ``"2.3%"``.
    """

    return format_percentage(value, decimals)


###############################################################################
#                            AGENT CONSTRUCTION                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired with our finance-domain tools.

    Args:
        model_name (str): Name/ID of the chat model (e.g., ``"gpt-3.5-turbo"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tools = [
        list_entities_by_category_tool,
        get_price_tool,
        get_dividend_tool,
        list_index_components_tool,
        calculate_percentage_decrease_tool,
        absolute_difference_tool,
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep logs minimal
        return_full_result=True,
    )


###############################################################################
#                        SERIALISATION FOR VERBOSE LOGS                      #
###############################################################################

def _serialise(obj: Any) -> Any:
    """Convert *obj* into something that can be JSON-serialised."""

    # Primitive types are fine
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj

    # smolagents message objects expose `.role` & `.content`
    if hasattr(obj, "role") and hasattr(obj, "content"):
        return {"role": getattr(obj, "role"), "content": getattr(obj, "content")}

    # Sequences – recurse
    if isinstance(obj, (list, tuple)):
        return [_serialise(x) for x in obj]

    # Dictionaries – recurse
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}

    # Fallback – use str()
    return str(obj)


###############################################################################
#                              CLI ENTRY-POINT                               #
###############################################################################

def main() -> None:
    """Run the agent on the given prompt and store both short & verbose output."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(run_result.output).strip())
    Path(args.output_verbose).write_text(json.dumps(_serialise(run_result), indent=2))


if __name__ == "__main__":
    main()
