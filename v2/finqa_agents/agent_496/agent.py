import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
#  Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific logic (our augmented toolset)                               
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_movement_type_id,
    get_absolute_amount_for_movement,
    compute_percentage_change,
    get_reductions_series,
    compute_percentage_change_for_movement,
    list_all_movement_types,
    get_acquisition_details,
    get_tax_credit_carryforward,
)

###############################################################################
#                           smolagents TOOL WRAPPERS                          #
###############################################################################
# NOTE:  Each wrapped function *must* contain complete Google-style docstrings
#        with explicit "Args" / "Returns" sections so that smolagents can build
#        a JSON schema automatically.                                          
###############################################################################


@_make_tool
def get_movement_type_id_tool(movement_name: str) -> int:  # noqa: D401
    """Return the numeric identifier for a valuation-allowance movement.

    Args:
        movement_name: Human-readable movement name, e.g., ``"reductions"``.

    Returns:
        Integer ``type_id`` associated with *movement_name* inside the
        database.
    """
    return get_movement_type_id(movement_name)


@_make_tool
def get_absolute_amount_for_movement_tool(year: int, movement_name: str) -> float:  # noqa: D401,E501
    """Retrieve the absolute (always positive) amount for *movement_name*.

    Args:
        year: Fiscal year of interest (e.g., ``2016``).
        movement_name: Valuation movement category (e.g., ``"reductions"``).

    Returns:
        The absolute dollar value (float) recorded for *movement_name* in
        the specified *year*.
    """
    return get_absolute_amount_for_movement(year, movement_name)


@_make_tool
def compute_percentage_change_tool(original_value: float, new_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage change from *original_value* to *new_value*.

    Args:
        original_value: The starting (base) value.
        new_value: The ending (comparison) value.

    Returns:
        Percentage change expressed as a float.  A positive number indicates
        an increase; negative indicates a decrease.
    """
    return compute_percentage_change(original_value, new_value)


@_make_tool
def get_reductions_series_tool(start_year: int, end_year: int) -> Dict[int, float]:  # noqa: D401,E501
    """Return a mapping of fiscal year ➜ absolute reductions amount.

    Args:
        start_year: First fiscal year in the desired range (inclusive).
        end_year: Last fiscal year in the desired range (inclusive).

    Returns:
        Dictionary ``{year: amount}`` covering all years in the interval.
    """
    return get_reductions_series(start_year, end_year)


@_make_tool
def compute_percentage_change_for_movement_tool(
    movement_name: str, start_year: int, end_year: int
) -> float:  # noqa: D401,E501
    """Convenience wrapper that combines fetching and calculation.

    Args:
        movement_name: Movement category (e.g., ``"reductions"``).
        start_year: Base fiscal year.
        end_year: Comparison fiscal year.

    Returns:
        Percentage change in *movement_name* between *start_year* and
        *end_year*.
    """
    return compute_percentage_change_for_movement(movement_name, start_year, end_year)


# -------------------------- Distraction / misc. -----------------------------


@_make_tool
def list_all_movement_types_tool() -> List[str]:  # noqa: D401
    """List every movement type present in the database.

    Returns:
        Alphabetically sorted list of movement names.
    """
    return list_all_movement_types()


@_make_tool
def get_acquisition_details_tool(company_name: str) -> Optional[Tuple[int, float]]:  # noqa: D401,E501
    """Return acquisition information for *company_name* (decoy tool).

    Args:
        company_name: Name of the acquisition target (case-insensitive).

    Returns:
        ``(fiscal_year, purchase_price)`` tuple if found, otherwise ``None``.
    """
    return get_acquisition_details(company_name)


@_make_tool
def get_tax_credit_carryforward_tool(year: int) -> float:  # noqa: D401
    """Return state tax-credit carry-forward amount (irrelevant decoy).

    Args:
        year: Fiscal year.

    Returns:
        Amount of state tax-credit carry-forwards recorded for *year*.
    """
    return get_tax_credit_carryforward(year)


###############################################################################
#                               AGENT BUILDER                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to our tool wrappers.

    Args:
        model_name: Chat model to use (default ``"gpt-3.5-turbo-0613"``).
        api_key: Optional API key for the model provider.
        api_base: Optional custom base URL for OpenAI-compatible APIs.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        get_movement_type_id_tool,
        get_absolute_amount_for_movement_tool,
        compute_percentage_change_tool,
        get_reductions_series_tool,
        compute_percentage_change_for_movement_tool,
        list_all_movement_types_tool,
        get_acquisition_details_tool,
        get_tax_credit_carryforward_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                    CLI                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the valuation-allowance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the provider (if any)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent ---------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # ToolCallingAgentResult

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise messages for verbose output
    serialised_msgs = []
    for msg in result.messages:
        if hasattr(msg, "to_dict"):
            serialised_msgs.append(msg.to_dict())
        else:
            serialised_msgs.append(str(msg))

    verbose_payload = {
        "answer": final_answer,
        "messages": serialised_msgs,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
