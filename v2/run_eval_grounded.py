import os
import shutil
import subprocess
import concurrent.futures
from pathlib import Path

from pydantic_settings import BaseSettings
from pydantic import Field
from tqdm import tqdm

src_runner_dir = Path('agent_runners')

class Settings(BaseSettings, cli_parse_args=True, cli_enforce_required=True):
    model: str = Field(..., cli_name="model")
    output: str = Field(..., cli_name="output (no extension)")
    runner: str = Field("LI_native", cli_name="runner")

    api_key: str | None = Field(None, cli_name="api_key")
    api_base: str | None = Field(None, cli_name="api_base")

OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"


def apply_provider_defaults(settings: "Settings") -> "Settings":
    """Models named ``openrouter/<vendor>/<model>`` are routed through OpenRouter.

    The prefix is stripped and, unless given explicitly, the endpoint and key
    default to OpenRouter's OpenAI-compatible API (``OPENROUTER_API_KEY``).
    """
    if settings.model.startswith("openrouter/"):
        settings.model = settings.model.removeprefix("openrouter/")
        settings.api_base = settings.api_base or OPENROUTER_API_BASE
        settings.api_key = settings.api_key or os.environ.get("OPENROUTER_API_KEY")
    return settings


def run_agent(agent_dir: Path, output_dir: Path, settings: Settings):
    """
    Runs the agent in the specified directory.
    """
    try:
        # print(f"Running agent in {agent_dir}")

        # copy agent_runner.py to agent_dir
        shutil.copy(src_runner_dir / (settings.runner + '.py'), agent_dir / 'runner.py')

        output_name = (output_dir / (agent_dir.name + ".txt")).absolute()
        verbose_name = (output_dir / (agent_dir.name + "_verbose.json")).absolute()

        cmd = [
            "python", "runner.py",
            "--system_prompt_file", "agent_system_prompt.txt",
            "--output", str(output_name),
            "--output_verbose", str(verbose_name),
            "--model_name", settings.model
        ]

        if settings.api_key:
            cmd.append("--api_key")
            cmd.append(settings.api_key)
        if settings.api_base:
            cmd.append("--api_base")
            cmd.append(settings.api_base)

        # Run the command
        # We use cwd=agent_dir to emulate 'cd $d'
        result = subprocess.run(
            cmd,
            cwd=agent_dir,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            print(f"Agent in {agent_dir} failed with return code {result.returncode}")
            print(f"Stderr: {result.stderr}")
        else:
            pass
            # print(f"Agent in {agent_dir} finished successfully.")
            # print(f"Stdout: {result.stdout}") # Optional: print stdout

    except Exception as e:
        print(f"Exception running agent in {agent_dir}: {e}")

def main():
    settings = Settings()
    settings = apply_provider_defaults(settings)
    root_dir = Path.cwd()
    finqa_agents_dir = root_dir / "finqa_agents"

    if not finqa_agents_dir.exists():
        print(f"Directory {finqa_agents_dir} does not exist.")
        return

    # List all subdirectories in finqa_agents
    agent_dirs = [
        d for d in finqa_agents_dir.iterdir()
        if d.is_dir()
    ]

    # Sort for consistent order (optional but good for debugging)
    agent_dirs.sort()

    print(f"Found {len(agent_dirs)} agent directories.")

    output_dir = root_dir / "exp" / settings.output
    output_dir.mkdir(parents=True, exist_ok=True)

    # Run in parallel with 8 workers
    max_workers = 8
    progress = tqdm(total=len(agent_dirs), desc="Running agents")
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        futures = [
            executor.submit(run_agent, agent_dir, output_dir, settings)
            for agent_dir in agent_dirs
        ]

        # Wait for completion
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
                progress.update(1)
            except Exception as e:
                print(f"A thread failed with exception: {e}")

if __name__ == "__main__":
    main()
