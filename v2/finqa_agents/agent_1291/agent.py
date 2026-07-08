import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (present in evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    list_years_for_company,
    get_cumulative_value_for_company,
    find_benchmark_id,
    list_years_for_benchmark,
    get_cumulative_value_for_benchmark,
)

###############################################################################
# Wrapper helpers – enrich raw functions with docstrings that smolagents can
#                       auto-convert to JSON schemas.
###############################################################################

@make_tool
def find_company_id_tool(company_name: str) -> int:  # noqa: D401 – tool stub
    """Resolve a company name to its internal numeric id.

    Args:
        company_name: The textual (case-insensitive) name of the company, e.g.
            "jpmorgan chase".

    Returns:
        The integer primary-key id that uniquely identifies the company inside
        the database.
    """
    return find_company_id(company_name)


@make_tool
def list_years_for_company_tool(company_id: int) -> List[int]:
    """List calendar years for which cumulative-return data exist for a company.

    Args:
        company_id: The numeric id obtained from *find_company_id_tool*.

    Returns:
        A sorted list of four-digit years (e.g. ``[2013, 2014, 2015, 2016]``).
    """
    return list_years_for_company(company_id)


@make_tool
def get_cumulative_value_for_company_tool(company_id: int, year: int) -> float:
    """Fetch the cumulative total-return value for a company in a given year.

    Args:
        company_id: Numeric id of the company.
        year: Calendar year (e.g. ``2018``).

    Returns:
        The cumulative dollar value (base 100) reported for the specified year
        and company – for example ``189.57``.
    """
    return get_cumulative_value_for_company(company_id, year)

# --------------------  Additional benchmark-related tools ------------------- #

@make_tool
def find_benchmark_id_tool(benchmark_name: str) -> int:
    """Resolve a benchmark name to its numeric id.

    Args:
        benchmark_name: Textual benchmark name such as "s&p 500 index".

    Returns:
        Integer id that represents the benchmark in the database.
    """
    return find_benchmark_id(benchmark_name)


@make_tool
def list_years_for_benchmark_tool(benchmark_id: int) -> List[int]:
    """Return calendar years for which data exist for a benchmark.

    Args:
        benchmark_id: Numeric id obtained from *find_benchmark_id_tool*.

    Returns:
        Sorted list of years available for that benchmark.
    """
    return list_years_for_benchmark(benchmark_id)


@make_tool
def get_cumulative_value_for_benchmark_tool(benchmark_id: int, year: int) -> float:
    """Retrieve a benchmark's cumulative value for a given year.

    Args:
        benchmark_id: Numeric id of the benchmark.
        year: Calendar year of interest.

    Returns:
        Cumulative total-return dollar value for the benchmark & year.
    """
    return get_cumulative_value_for_benchmark(benchmark_id, year)

###############################################################################
# Factory for the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to the above tools."""

    tool_objs: List[Tool] = [
        find_company_id_tool,
        list_years_for_company_tool,
        get_cumulative_value_for_company_tool,
        find_benchmark_id_tool,
        list_years_for_benchmark_tool,
        get_cumulative_value_for_benchmark_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,          # generous but bounded
        verbosity_level=20,    # include chain-of-thought & tool traces
        return_full_result=True,
    )

###############################################################################
# Command-line entry point
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent and persist its answer + reasoning trace."""

    parser = argparse.ArgumentParser(description="Execute the JPMorgan return QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be saved",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # Robustly extract the answer string (API may evolve)
    final_answer: str = getattr(run_result, "output", str(run_result)).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Save verbose reasoning trace for debugging
    verbose_payload = {
        "answer": final_answer,
        # repr() used because run_result.messages can contain non-serialisable objects
        "messages": repr(getattr(run_result, "messages", "<unavailable>")),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
