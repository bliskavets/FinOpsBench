import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency (provided in evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # noqa: F401 – imported for side-effect
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – the package is expected to exist in the judge
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it with `pip install smolagents` if you are executing locally."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions (actual business logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – deliberately after import guard
    list_years_with_component_data,
    list_component_types,
    get_component_fair_value,
    get_all_components_for_year,
    get_total_fair_value_summary,
    get_random_decoy_metric,
)

###############################################################################
#                      Thin wrappers exposed as *tools*                       #
###############################################################################
# NOTE:  The smolagents library auto-generates JSON schemas from the function
#        signatures *and* their docstrings.  Therefore **every argument must be
#        documented**; otherwise an exception is raised.                       #
###############################################################################


@_make_tool
def list_years_with_component_data_tool() -> List[int]:
    """Return the calendar years for which *any* RSU component data exists.

    This is a metadata discovery helper – useful to learn what years are
    represented in the database before drilling into specific figures.

    Returns:
        A list of years sorted in ascending order (e.g. ``[2011, 2012, …]``).
    """

    return list_years_with_component_data()


@_make_tool
def list_component_types_tool() -> List[str]:
    """Return the recognised RSU component types stored in the database.

    Examples of component types are ``service_only``, ``internal_performance``
    and ``market``.

    Returns:
        A list of component-type strings.
    """

    return list_component_types()


@_make_tool
def get_component_fair_value_tool(year: int, component_type: str) -> float:
    """Return the fair value **(in millions USD)** for a single component.

    Args:
        year: Calendar year for which the vested-RSU data is requested.
        component_type: One of the component types obtained from
            :pyfunc:`list_component_types_tool`, e.g. ``"service_only"``.

    Returns:
        The fair value (millions USD) associated with *that* component in the
        specified year.
    """

    return get_component_fair_value(year, component_type)


@_make_tool
def get_all_components_for_year_tool(year: int) -> Dict[str, float]:
    """Return a mapping of *all* component values for the specified year.

    Args:
        year: Calendar year of interest (e.g., ``2014``).

    Returns:
        A dictionary ``{component_type: fair_value}`` where *fair_value* is in
        millions of USD.  If the year is not present, an empty dict is
        returned.
    """

    return get_all_components_for_year(year)


@_make_tool
def get_total_fair_value_summary_tool(year: int) -> float:
    """Return the **pre-computed** total RSU fair value for a given year.

    Some years have a stored aggregate value whereas others require manual
    aggregation of components.  When a summary value is absent this tool will
    raise ``ValueError`` so that the calling agent can decide to fall back to
    per-component summation.

    Args:
        year: Calendar year whose summary value is requested.

    Returns:
        Total fair value for RSUs that *vested* in the specified year (millions
        USD).
    """

    return get_total_fair_value_summary(year)


# A deliberate distraction – truthful but irrelevant for the target query.
@_make_tool
def get_random_decoy_metric_tool(year: int) -> float:
    """Return an *irrelevant* synthetic metric for the given year.

    This data point (derived deterministically inside the DB) concerns, for
    example, RSUs *forfeited* rather than vested.  It is included to increase
    the action space but is **not** required for answering the primary
    question.

    Args:
        year: Calendar year for which to generate the decoy metric.

    Returns:
        A bogus but consistent float value.
    """

    return get_random_decoy_metric(year)


###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    The agent is wired to the tools defined above and uses an OpenAI-compatible
    chat model to decide when/if each tool should be invoked.

    Args:
        model_name: Identifier for the chat model (default: ``gpt-3.5-turbo-0613``).
        api_key: OpenAI API key (propagated to ``OpenAIModel``).
        api_base: Optional custom OpenAI-compatible API base URL.

    Returns:
        A configured :class:`ToolCallingAgent` ready for execution.
    """

    tool_objs = [
        list_years_with_component_data_tool,
        list_component_types_tool,
        get_component_fair_value_tool,
        get_all_components_for_year_tool,
        get_total_fair_value_summary_tool,
        get_random_decoy_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,          # limit reasoning length
        verbosity_level=20,    # include reasoning & tool calls in verbose log
        return_full_result=True,
    )
    return agent


###############################################################################
#                           CLI entry-point                                   #
###############################################################################

def main() -> None:
    """Run the agent on a supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser("Run the RSU-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File for the agent's FINAL answer (plain text)")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build the agent
    # ------------------------------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # ------------------------------------------------------------------
    # 3️⃣  Run the agent – internally decides when/how to call tools
    # ------------------------------------------------------------------
    result = agent.run(system_prompt)

    # The result object exposes `.output` (final answer) and `.to_dict()` (full trace)
    final_answer: str = (result.output if hasattr(result, "output") else str(result)).strip()

    # ------------------------------------------------------------------
    # 4️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise verbose trace (fallback to string if `.to_dict()` is not implemented)
    try:
        verbose_payload: Any = result.to_dict()  # type: ignore[attr-defined]
    except Exception:
        verbose_payload = str(result)

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
