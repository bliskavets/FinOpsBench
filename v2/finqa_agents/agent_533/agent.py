import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation env must supply it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_years_with_allowance_type,
    get_total_allowance_for_year_and_type,
    list_projects_for_year_and_type,
    get_allowance_for_project,
)

# ---------------------------------------------------------------------------
# Thin wrappers that expose the Python functions above to the LLM via the
# smolagents @tool decorator.  **IMPORTANT**: smolagents requires that every
# argument appearing in the function signature is documented under an "Args:"
# section in the docstring; otherwise the JSON schema generation step fails.
# ---------------------------------------------------------------------------


@_tool
def get_years_with_allowance_type_tool(allowance_type_name: str) -> List[int]:
    """Return all fiscal years that include at least one record for a given
    allowance type.

    Args:
        allowance_type_name: The name of the allowance category (e.g.
            "borrowed", "other").

    Returns:
        A list of fiscal years (ints) sorted from newest to oldest.
    """
    return get_years_with_allowance_type(allowance_type_name)


@_tool
def get_total_allowance_for_year_and_type_tool(year: int, allowance_type_name: str) -> int:
    """Return the *aggregate* allowance amount for the specified year & type.

    Args:
        year: Fiscal year of interest (e.g. 2018).
        allowance_type_name: Allowance category (e.g. "borrowed").

    Returns:
        The total dollar amount (integer) aggregated across all projects.
    """
    return get_total_allowance_for_year_and_type(year, allowance_type_name)


@_tool
def list_projects_for_year_and_type_tool(year: int, allowance_type_name: str) -> List[str]:
    """List projects that booked the given allowance type in the specified year.

    Args:
        year: Fiscal year to inspect.
        allowance_type_name: Allowance category to filter by.

    Returns:
        A list of project names (strings).
    """
    return list_projects_for_year_and_type(year, allowance_type_name)


@_tool
def get_allowance_for_project_tool(year: int, project_name: str, allowance_type_name: str) -> int:
    """Retrieve the allowance amount for a single project / year / type combo.

    Args:
        year: Fiscal year.
        project_name: Name of the construction project.
        allowance_type_name: Allowance category (e.g. "borrowed").

    Returns:
        The dollar amount (int) for that specific record, or 0 if missing.
    """
    return get_allowance_for_project(year, project_name, allowance_type_name)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent instance wired up with our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure the smolagents.ToolCallingAgent."""

    tools = [
        get_years_with_allowance_type_tool,
        get_total_allowance_for_year_and_type_tool,
        list_projects_for_year_and_type_tool,
        get_allowance_for_project_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,          # ample for this simple task
        verbosity_level=20,    # keep intermediate reasoning for verbose log
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the agent with the supplied system prompt and persist results."""

    parser = argparse.ArgumentParser(description="Invoke the financial-QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer to")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the model provider")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs (simple answer + verbose JSON)
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()