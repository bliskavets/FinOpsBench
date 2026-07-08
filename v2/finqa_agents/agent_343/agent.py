import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents must be available in the execution env.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years_with_parameter,
    get_latest_revision_for_parameter_year,
    get_parameter_value_for_year_revision,
    compute_range,
    # supplementary (decoy) helpers
    get_parameter_category,
    get_average_parameter_value,
)

###############################################################################
#  Tool wrappers – expose functions to the LLM via the @tool decorator
###############################################################################


@_make_tool
def list_fiscal_years_with_parameter_tool(parameter_name: str) -> List[int]:
    """Return the fiscal years for which the database holds *any* revision of
    the supplied parameter.

    Args:
        parameter_name: The parameter to look up (e.g. "expected volatility").

    Returns:
        A **sorted** list of fiscal-year integers, e.g. ``[2007, 2008, 2009]``.
    """

    return list_fiscal_years_with_parameter(parameter_name)


@_make_tool
def get_latest_revision_for_parameter_year_tool(year: int, parameter_name: str) -> int:
    """Return the highest revision number that exists for *parameter_name* in
    the specified fiscal *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2009``).
        parameter_name: Parameter to inspect (e.g. ``"expected volatility"``).

    Returns:
        The latest revision number as an ``int`` (e.g. ``2``).
    """

    return get_latest_revision_for_parameter_year(year, parameter_name)


@_make_tool
def get_parameter_value_for_year_revision_tool(
    year: int,
    parameter_name: str,
    revision: Optional[int] = None,
) -> float:
    """Retrieve the numeric value for *parameter_name* in *year* at *revision*.

    Args:
        year: Fiscal year (e.g. ``2008``).
        parameter_name: Parameter of interest (e.g. ``"expected volatility"``).
        revision: Specific revision number.  If ``None`` (default), the latest
            revision recorded in the database is used automatically.

    Returns:
        The parameter value as a ``float``; for expected volatility this is the
        percentage figure (e.g. ``67.2``).
    """

    return get_parameter_value_for_year_revision(year, parameter_name, revision)


@_make_tool
def compute_range_tool(values: List[float]) -> float:
    """Compute the numerical range (``max – min``) of *values*.

    Args:
        values: A list of numeric values (floats).

    Returns:
        The range of the list (largest minus smallest) as a ``float``.
    """

    return compute_range(values)


# -----------------------  supplementary / decoy tools  ----------------------


@_make_tool
def get_parameter_category_tool(parameter_name: str) -> str:
    """Return the *category* of ``parameter_name`` (e.g. "volatility", "rate").

    Args:
        parameter_name: Name of the parameter.

    Returns:
        The category string stored in the database.
    """

    return get_parameter_category(parameter_name)


@_make_tool
def get_average_parameter_value_tool(parameter_name: str) -> float:
    """Return the average value (across years & revisions) for *parameter_name*.

    Args:
        parameter_name: Name of the parameter.

    Returns:
        Average numeric value across all observations for this parameter.
    """

    return get_average_parameter_value(parameter_name)


###############################################################################
# Helper that wires an OpenAI-backed model to a ToolCallingAgent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a **smolagents** ``ToolCallingAgent`` with our tools.

    Args:
        model_name: OpenAI chat model identifier (default ``gpt-3.5-turbo-0613``).
        api_key:  OpenAI API key – pass ``None`` if the env var is already set.
        api_base: Optional alternate OpenAI base URL.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        list_fiscal_years_with_parameter_tool,
        get_latest_revision_for_parameter_year_tool,
        get_parameter_value_for_year_revision_tool,
        compute_range_tool,
        # decoys
        get_parameter_category_tool,
        get_average_parameter_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,  # generous budget for multi-hop reasoning
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#  Main CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-enabled agent on the supplied system prompt and save output."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing full agent output incl. reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract final answer text
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 4️⃣  Persist the succinct answer
    Path(args.output).write_text(final_answer.strip())

    # 5️⃣  Persist verbose diagnostic payload
    verbose_payload = {
        "output": final_answer.strip(),
        "messages": str(getattr(result, "messages", "N/A")),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
