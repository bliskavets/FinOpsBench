import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides the pkg
    raise ImportError(
        "The 'smolagents' Python package is required. Install via\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementations live in tools_augmented.py.  We import them
# and wrap them with @tool so that the LLM can call them.  **Only** the tools
# required (plus a couple of harmless helper / enumeration tools) for the
# pension task are exposed.  All other experimental code from earlier drafts
# has been removed to avoid import errors and namespace collisions.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_retirement_plans as _list_all_retirement_plans,
    get_plan_id_by_name as _get_plan_id_by_name,
    get_primary_us_pension_plan_name as _get_primary_us_pension_plan_name,
    get_expected_return_on_plan_assets as _get_expected_return_on_plan_assets,
    compute_absolute_difference as _compute_absolute_difference,
)

# ╭─────────────────────────────── Tool wrappers ─────────────────────────────╮
# │ Each wrapper includes **full Google-style docstrings** so that            │
# │ `smolagents` can automatically derive a JSON schema for arguments/return │
# │ values.                                                                  │
# ╰──────────────────────────────────────────────────────────────────────────╯


@_make_tool
def list_all_retirement_plans_tool() -> List[str]:
    """Return the names of *all* retirement plans stored in the records.

    Returns:
        List[str]: A list of human-readable plan names ordered by internal ID.
    """

    return _list_all_retirement_plans()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> int:
    """Translate a plan *name* to its numeric identifier.

    Args:
        plan_name (str): The exact, human-readable name of the retirement plan
            (e.g., "Primary U.S. Pension Plan").

    Returns:
        int: The corresponding internal ``plan_id``.
    """

    return _get_plan_id_by_name(plan_name)


@_make_tool
def get_primary_us_pension_plan_name_tool() -> str:
    """Return the canonical name of the company’s primary U.S. pension plan.

    This is merely a convenience helper so the agent needn’t hard-code the
    string literal itself.

    Returns:
        str: Canonical name of the primary U.S. pension plan.
    """

    return _get_primary_us_pension_plan_name()


@_make_tool
def get_expected_return_on_plan_assets_tool(plan_id: int, year: int) -> int:
    """Fetch the expected return on plan assets for a given plan/year.

    Args:
        plan_id (int): Numeric identifier of the retirement plan obtained via
            ``get_plan_id_by_name_tool``.
        year (int): Four-digit fiscal year (e.g., ``2013``).

    Returns:
        int: The expected return expressed in *millions* of USD (may be
            negative).
    """

    return _get_expected_return_on_plan_assets(plan_id, year)


@_make_tool
def compute_absolute_difference_tool(value_a: int, value_b: int) -> int:
    """Compute the absolute difference between two integers.

    Args:
        value_a (int): First numeric value.
        value_b (int): Second numeric value.

    Returns:
        int: ``|value_a − value_b|``
    """

    return _compute_absolute_difference(value_a, value_b)


# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the pension-analysis tool suite.

    Args:
        model_name (str, optional): Chat-model identifier compatible with the
            OpenAI API. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI API key, if required by the runtime.
        api_base (str, optional): Alternative base URL for an OpenAI-compatible
            endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to execute with our tools.
    """

    tools = [
        list_all_retirement_plans_tool,
        get_plan_id_by_name_tool,
        get_primary_us_pension_plan_name_tool,
        get_expected_return_on_plan_assets_tool,
        compute_absolute_difference_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,            # plenty for this straightforward task
        return_full_result=True, # we want the full trace for evaluation
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative wrapper
    """Execute the LLM agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the pension-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent’s reasoning.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the OpenAI chat API.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if using a proxy endpoint).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for OpenAI-compatible deployments.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 4️⃣  Persist verbose reasoning trace for debugging / eval
    verbose_payload = {
        "final_answer": result.output.strip(),
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
