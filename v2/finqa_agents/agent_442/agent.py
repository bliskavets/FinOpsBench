import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# External dependencies ------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic imported from our augmented toolset ----------
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_year_for_query,
    get_year_id,
    get_obligation_header_id,
    get_breakdown_components,
    sum_amounts,
    list_obligation_types,
    get_operating_lease_total,
    calculate_percentage,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################
# IMPORTANT:  For smolagents to build a JSON-schema automatically from each   #
#             function's docstring, **every argument** must be documented in  #
#             an "Args:" section (Google-style) or the library will throw a   #
#             DocstringParsingException.                                      #
###############################################################################


@_make_tool
def resolve_year_for_query_tool(year_input: int) -> int:  # noqa: D401
    """Resolve a possibly mistyped calendar year.

    Args:
        year_input: The year value extracted from the question (e.g., ``2107``).

    Returns:
        A valid calendar year that exists inside the database (e.g., ``2017``).
    """
    return resolve_year_for_query(year_input)


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Translate a *calendar* year into the internal surrogate key.

    Args:
        calendar_year: Year such as ``2017`` returned by
            ``resolve_year_for_query_tool``.

    Returns:
        The corresponding ``Years.id`` primary-key stored in the database.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_obligation_header_id_tool(year_id: int, obligation_type_name: str) -> int:
    """Return the *ObligationsHeader* id for a given year/type pair.

    Args:
        year_id: The integer primary-key from the ``Years`` table.
        obligation_type_name: Human-readable obligation type, for example
            ``"Financing Obligation"``.

    Returns:
        The integer primary-key from the ``ObligationsHeader`` table that matches
        the supplied inputs.
    """
    return get_obligation_header_id(year_id, obligation_type_name)


@_make_tool
def get_breakdown_components_tool(
    header_id: int, desired_components: Optional[List[str]] = None
) -> Dict[str, float]:
    """Fetch component amounts (in millions) for the given obligation header.

    Args:
        header_id: Primary-key from ``ObligationsHeader``.
        desired_components: Optional list of component type strings to filter
            by (e.g., ``["short_term", "long_term"]``). If *None*, all
            components are returned.

    Returns:
        Mapping ``{component_type: amount_million}``.
    """
    components = get_breakdown_components(
        header_id, None if desired_components is None else tuple(desired_components)
    )
    return components


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the rounded sum (2 decimal places) of a list of amounts.

    Args:
        amounts: List of numeric values (floats or ints) expressed in millions
            of USD.

    Returns:
        The arithmetic sum of the *amounts* rounded to two decimal places.
    """
    return sum_amounts(amounts)

# ---------------------------------------------------------------------------
# Supplementary / potential-distractor tools (not required for optimal plan)
# ---------------------------------------------------------------------------


@_make_tool
def list_obligation_types_tool() -> List[str]:
    """List all obligation-type names present in the database.

    Returns:
        A list of obligation-type strings, e.g., ``["Financing Obligation", ...]``.
    """
    return list_obligation_types()


@_make_tool
def get_operating_lease_total_tool(year: int) -> float:
    """Retrieve total operating-lease payments for a given calendar year.

    Args:
        year: Calendar year of interest (e.g., ``2017``).

    Returns:
        The operating-lease total expressed in millions of USD.
    """
    return get_operating_lease_total(year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:
    """Calculate a percentage ratio.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        ``(part / whole) × 100`` rounded to two decimal places.
    """
    return calculate_percentage(part, whole)

###############################################################################
#                              Agent factory                                 #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Assemble a ToolCallingAgent wired to all tool wrappers defined above.

    Args:
        model_name: HuggingFace / OpenAI chat-model identifier.
        api_key: API key for the OpenAI endpoint (may be *None* if environment
            variable is set).
        api_base: Optional non-default base URL for the OpenAI-compatible API.

    Returns:
        An instance of ``ToolCallingAgent`` ready to be executed.
    """

    toolset = [
        resolve_year_for_query_tool,
        get_year_id_tool,
        get_obligation_header_id_tool,
        get_breakdown_components_tool,
        sum_amounts_tool,
        # Situational / distraction tools
        list_obligation_types_tool,
        get_operating_lease_total_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,
        verbosity_level=20,  # increase if deeper tracing is desired
        return_full_result=True,
    )
    return agent

###############################################################################
#                               CLI driver                                   #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point: run the agent on the supplied system prompt and save results."""

    parser = argparse.ArgumentParser(description="Run the financial-obligation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional).")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Serialise verbose trace
    verbose_payload: Dict[str, Optional[str]] = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
