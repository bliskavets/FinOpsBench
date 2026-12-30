FINQA_ROOT = '../FinQA'  # path to a checkout of https://github.com/czyssrs/FinQA

import json
from prompts import prompt_template
import sys
from pydantic import BaseModel, Field, ValidationError
from prompts import error_fixation_prompt_template
from openai import OpenAI
import os
import shutil
from rewrite_agents_using_template import generate_tool_proxy
import subprocess
import traceback
from typing import Tuple


model_id = 'o3'
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


step_files = """
initial_solution.py
synthetic_db_generator.py
tools.py
correct_plan.py
synthetic_db_generator_augmented.py
tools_augmented.py
correct_plan_augmented.py
agent_system_prompt.txt
agent.py
test_agent.py
""".strip().split('\n')


class InitialSolutionSchema(BaseModel):
    initial_solution_py: str = Field(
        ..., description="initial_solution.py content"
    )

class SyntheticDbGeneratorSchema(BaseModel):
    synthetic_db_generator_py: str = Field(
        ..., description="synthetic_db_generator.py content"
    )

class ToolsSchema(BaseModel):
    tools_py: str = Field(
        ..., description="tools.py content"
    )

class CorrectPlanSchema(BaseModel):
    correct_plan_py: str = Field(
        ..., description="correct_plan.py content"
    )

class SyntheticDbGeneratorAugmentedSchema(BaseModel):
    synthetic_db_generator_augmented_py: str = Field(
        ..., description="synthetic_db_generator_augmented.py content"
    )

class ToolsAugmentedSchema(BaseModel):
    tools_augmented_py: str = Field(
        ..., description="tools_augmented.py content"
    )

class CorrectPlanAugmentedSchema(BaseModel):
    correct_plan_augmented_py: str = Field(
        ..., description="correct_plan_augmented.py content"
    )

class AgentSystemPromptSchema(BaseModel):
    agent_system_prompt_txt: str = Field(
        ..., description="agent_system_prompt.txt content"
    )

class AgentSchema(BaseModel):
    agent_py: str = Field(
        ..., description="agent.py content"
    )

class TestAgentSchema(BaseModel):
    test_agent_py: str = Field(
        ..., description="test_agent.py content"
    )


RESPONSE_SCHEMA_CLASSES = {
    1: InitialSolutionSchema,
    2: SyntheticDbGeneratorSchema,
    3: ToolsSchema,
    4: CorrectPlanSchema,
    5: SyntheticDbGeneratorAugmentedSchema,
    6: ToolsAugmentedSchema,
    7: CorrectPlanAugmentedSchema,
    8: AgentSystemPromptSchema,
    9: AgentSchema,
    10: TestAgentSchema,
}


def make_error_fixation_prompt(sample, current_step, sample_dir, traceback, provide_additional_agent_file=True):
    pre_text = make_pre_text(sample)
    table = make_table_for_sample(sample)
    post_text = make_post_text(sample)
    question = sample['qa']['question']
    answer = sample['qa']['answer']
    
    step_files_pathes = [f'{sample_dir}/{step_file}' for step_file in step_files[:current_step]]
    past_information = []
    for step_idx, (step_file, step_file_path) in enumerate(zip(step_files, step_files_pathes)):
        with open(step_file_path, 'r') as f:
            body = f.read()
        text = f"""Step {step_idx + 1}. {step_file}:
```python
{body}
```"""
        past_information.append(text)
    
    past_information = '\n'.join(past_information)

    if provide_additional_agent_file:
        with open(f'../finqa_agents/agent_0/agent.py', 'r') as f:
            additional_agent_file_content = f.read()
        additional_agent_file_content = f"""Additional agent file content (agent.py):
```python
{additional_agent_file_content}
```
"""
    else:
        additional_agent_file_content = ''

    prompt = error_fixation_prompt_template.format(
        pre_text=pre_text,
        table=table,
        post_text=post_text,
        question=question,
        answer=answer,
        past_information=past_information,
        current_step=current_step,
        additional_agent_file_content=additional_agent_file_content,
        traceback=traceback,
    )

    return prompt, RESPONSE_SCHEMA_CLASSES[current_step]


def make_long_prompt(sample, current_step, sample_dir, provide_additional_agent_file=False):
    pre_text = make_pre_text(sample)
    table = make_table_for_sample(sample)
    post_text = make_post_text(sample)
    question = sample['qa']['question']
    answer = sample['qa']['answer']
    
    step_files_pathes = [f'{sample_dir}/{step_file}' for step_file in step_files[:current_step - 1]]
    past_information = []
    for step_idx, (step_file, step_file_path) in enumerate(zip(step_files, step_files_pathes)):
        with open(step_file_path, 'r') as f:
            body = f.read()
        text = f"""Step {step_idx + 1}. {step_file}:
```python
{body}
```"""
        past_information.append(text)
    
    past_information = '\n'.join(past_information)

    if provide_additional_agent_file:
        with open(f'../finqa_agents/agent_0/agent.py', 'r') as f:
            additional_agent_file_content = f.read()
        additional_agent_file_content = f"""Additional agent file:
```python
{additional_agent_file_content}
```
"""
    else:
        additional_agent_file_content = ''

    prompt = prompt_template.format(
        pre_text=pre_text,
        table=table,
        post_text=post_text,
        question=question,
        answer=answer,
        past_information=past_information,
        current_step=current_step,
        additional_agent_file_content=additional_agent_file_content,
    )

    return prompt, RESPONSE_SCHEMA_CLASSES[current_step]

with open(f'{FINQA_ROOT}/dataset/train.json', 'r') as f:
    train_data = json.load(f)

def make_table_for_sample(sample):
    lines = []
    lines.append('|' +'|'.join(sample['table'][0]) + '|')
    lines.append('|' +'|'.join(['-' for cell in sample['table'][0]]) + '|')
    for row in sample['table'][1:]:
        lines.append('|' +'|'.join(row) + '|')
    return '\n'.join(lines)


def make_pre_text(sample):
    return "\n".join(sample['pre_text'])


def make_post_text(sample):
    return "\n".join(sample['post_text'])


def make_qa_prompt(sample):
    return f"Question: {sample['qa']['question']}\nAnswer: {sample['qa']['answer']}"


def get_response(prompt, response_schema):
    response = client.responses.parse(
        model=model_id,
        input=[{"role": "user", "content": prompt}],
        text_format=response_schema,
    )
    return response.output_parsed.model_dump()


def run_bash(command: str) -> Tuple[int, str]:
    try:
        completed = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True
        )
        status_code = completed.returncode
        tb = completed.stderr.strip() if completed.stderr else ''
        return status_code, tb
    except Exception:
        # Something went wrong before or during subprocess creation
        return -1, traceback.format_exc()


def retry_on_error(func):
    def wrapper(*args, **kwargs):
        for attempt in range(5):
            try:
                return func(*args, **kwargs)
            except ValidationError:
                pass
    return wrapper


@retry_on_error
def step_1(sample, agent_id, dst_root):
    if not os.path.exists(f'{dst_root}/{agent_id}/initial_solution.py'):
        long_prompt, response_schema = make_long_prompt(sample, 1, f'{dst_root}/{agent_id}')
        result_initial_solution = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/initial_solution.py', 'w') as f:
            f.write(result_initial_solution['initial_solution_py'])
    
    # Run the initial solution and get the error message
    command = f"""
cd {dst_root}/{agent_id} && python3 initial_solution.py \
    --output {dst_root}/{agent_id}/initial_solution.txt
"""

    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 1, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/initial_solution.py', 'w') as f:
            f.write(result_error_fixation['initial_solution_py'])


@retry_on_error
def step_2(sample, agent_id, dst_root):
    if not os.path.exists(f'{dst_root}/{agent_id}/synthetic_db_generator.py'):
        long_prompt, response_schema = make_long_prompt(sample, 2, f'{dst_root}/{agent_id}')
        result_synthetic_db_generator = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/synthetic_db_generator.py', 'w') as f:
            f.write(result_synthetic_db_generator['synthetic_db_generator_py'])

    # Run the synthetic db generator and get the error message
    command = f"""
cd {dst_root}/{agent_id} && python3 synthetic_db_generator.py \
    --output {dst_root}/{agent_id}/synthetic_finance.db
"""
    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 2, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/synthetic_db_generator.py', 'w') as f:
            f.write(result_error_fixation['synthetic_db_generator_py'])


@retry_on_error
def step_3(sample, agent_id, dst_root):
    if not os.path.exists(f'{dst_root}/{agent_id}/tools.py'):
        long_prompt, response_schema = make_long_prompt(sample, 3, f'{dst_root}/{agent_id}')
        result_tools = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/tools.py', 'w') as f:
            f.write(result_tools['tools_py'])

    # Run the tools and get the error message
    command = f"""
cd {dst_root}/{agent_id} && python3 tools.py
"""
    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 3, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/tools.py', 'w') as f:
            f.write(result_error_fixation['tools_py'])


@retry_on_error
def step_4(sample, agent_id, dst_root):

    if not os.path.exists(f'{dst_root}/{agent_id}/correct_plan.py'):
        long_prompt, response_schema = make_long_prompt(sample, 4, f'{dst_root}/{agent_id}')
        result_correct_plan = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/correct_plan.py', 'w') as f:
            f.write(result_correct_plan['correct_plan_py'])

    # Run the correct plan and get the error message
    command = f"""
cd {dst_root}/{agent_id} && python3 correct_plan.py \
    --output {dst_root}/{agent_id}/correct_plan.txt
"""
    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 4, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/correct_plan.py', 'w') as f:
            f.write(result_error_fixation['correct_plan_py'])

@retry_on_error
def step_5(sample, agent_id, dst_root):

    if not os.path.exists(f'{dst_root}/{agent_id}/synthetic_db_generator_augmented.py'):
        long_prompt, response_schema = make_long_prompt(sample, 5, f'{dst_root}/{agent_id}')
        result_synthetic_db_generator_augmented = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/synthetic_db_generator_augmented.py', 'w') as f:
            f.write(result_synthetic_db_generator_augmented['synthetic_db_generator_augmented_py'])

    # Run the synthetic db generator augmented and get the error message
    command = f"""
cd {dst_root}/{agent_id} && python3 synthetic_db_generator_augmented.py \
    --output {dst_root}/{agent_id}/synthetic_finance.db
"""
    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 5, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/synthetic_db_generator_augmented.py', 'w') as f:
            f.write(result_error_fixation['synthetic_db_generator_augmented_py'])

@retry_on_error
def step_6(sample, agent_id, dst_root):

    if not os.path.exists(f'{dst_root}/{agent_id}/tools_augmented.py'):
        long_prompt, response_schema = make_long_prompt(sample, 6, f'{dst_root}/{agent_id}')
        result_tools_augmented = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/tools_augmented.py', 'w') as f:
            f.write(result_tools_augmented['tools_augmented_py'])

    # Run the tools augmented and get the error message
    command = f"""
cd {dst_root}/{agent_id} && python3 tools_augmented.py
"""
    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 6, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/tools_augmented.py', 'w') as f:
            f.write(result_error_fixation['tools_augmented_py'])

@retry_on_error
def step_7(sample, agent_id, dst_root):
    if not os.path.exists(f'{dst_root}/{agent_id}/correct_plan_augmented.py'):
        long_prompt, response_schema = make_long_prompt(sample, 7, f'{dst_root}/{agent_id}')
        result_correct_plan_augmented = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/correct_plan_augmented.py', 'w') as f:
            f.write(result_correct_plan_augmented['correct_plan_augmented_py'])

    # Run the correct plan augmented and get the error message

    command = f"""
cd {dst_root}/{agent_id} && python3 correct_plan_augmented.py \
    --output {dst_root}/{agent_id}/correct_plan_augmented.txt
"""
    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 7, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/correct_plan_augmented.py', 'w') as f:
            f.write(result_error_fixation['correct_plan_augmented_py'])

@retry_on_error
def step_8(sample, agent_id, dst_root):

    if not os.path.exists(f'{dst_root}/{agent_id}/agent_system_prompt.txt'):
        long_prompt, response_schema = make_long_prompt(sample, 8, f'{dst_root}/{agent_id}')
        result_agent_system_prompt = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/agent_system_prompt.txt', 'w') as f:
            f.write(result_agent_system_prompt['agent_system_prompt_txt'])


@retry_on_error
def step_9(sample, agent_id, dst_root):

    if not os.path.exists(f'{dst_root}/{agent_id}/agent.py'):
        long_prompt, response_schema = make_long_prompt(sample, 9, f'{dst_root}/{agent_id}', provide_additional_agent_file=True)
        result_agent = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/agent.py', 'w') as f:
            f.write(result_agent['agent_py'])

    # Run the agent and get the error message
    for attempt in range(10):
        command = f"""
cd {dst_root}/{agent_id} && python3 agent.py \
    --system_prompt_file {dst_root}/{agent_id}/agent_system_prompt.txt \
    --output {dst_root}/{agent_id}/agent_output.txt \
    --output_verbose {dst_root}/{agent_id}/agent_output_verbose.json \
    --api_key "$OPENAI_API_KEY" \
    --api_base https://api.openai.com/v1 \
    --model_name "gpt-4o-mini"
"""

        status, error_message = run_bash(command)

        print('Attempt', attempt)

        print('Status', status)
        print('Error message', error_message)
        print('-' * 100)

        if status != 0:
            error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 9, f'{dst_root}/{agent_id}', error_message)
            result_error_fixation = get_response(error_fixation_prompt, response_schema)
            with open(f'{dst_root}/{agent_id}/agent.py', 'w') as f:
                f.write(result_error_fixation['agent_py'])
        else:
            print('Success')
            break

@retry_on_error
def step_10(sample, agent_id, dst_root):
    if not os.path.exists(f'{dst_root}/{agent_id}/test_agent.py'):
        long_prompt, response_schema = make_long_prompt(sample, 10, f'{dst_root}/{agent_id}')
        result_test_agent = get_response(long_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/test_agent.py', 'w') as f:
            f.write(result_test_agent['test_agent_py'])

    # Run the test agent and get the error message
    command = f"""
cd {dst_root}/{agent_id} && python3 test_agent.py
"""
    status, error_message = run_bash(command)
    if status != 0:
        error_fixation_prompt, response_schema = make_error_fixation_prompt(sample, 10, f'{dst_root}/{agent_id}', error_message)
        result_error_fixation = get_response(error_fixation_prompt, response_schema)
        with open(f'{dst_root}/{agent_id}/test_agent.py', 'w') as f:
            f.write(result_error_fixation['test_agent_py'])


if __name__ == '__main__':
    DST_ROOT = '../environments'

    os.makedirs(DST_ROOT, exist_ok=True)


    for sample_id, sample in enumerate(train_data[:500]):
        if os.path.exists(f'{DST_ROOT}/agent_{sample_id}'):
            continue
        if sample['qa']['answer'].strip() == '':
            continue

        agent_id = f'agent_{sample_id}'

        os.makedirs(f'{DST_ROOT}/{agent_id}', exist_ok=True)

        print('Creating agent', agent_id)

        print('Executing step 1')

        step_1(sample, agent_id, DST_ROOT)

        print('Executing step 2')

        step_2(sample, agent_id, DST_ROOT)

        print('Executing step 3')

        step_3(sample, agent_id, DST_ROOT)

        print('Executing step 4')

        step_4(sample, agent_id, DST_ROOT)

        print('Executing step 5')

        step_5(sample, agent_id, DST_ROOT)

        print('Executing step 6')

        step_6(sample, agent_id, DST_ROOT)

        print('Executing step 7')

        step_7(sample, agent_id, DST_ROOT)
        
        print('Executing step 8')

        step_8(sample, agent_id, DST_ROOT)

        print('Executing step 9')

        step_9(sample, agent_id, DST_ROOT)

        generate_tool_proxy(
            f'{DST_ROOT}/{agent_id}',
            f'{DST_ROOT}/agent_0',
            client,
            'gpt-4.1',
            max_attempts=10,
            verbose=True,
        )

        # shutil.copy(
        #     f'{DST_ROOT}/agent_0/agent_runner.py',
        #     f'{DST_ROOT}/{agent_id}/agent_runner.py'
        # )

        # print('Executing step 10')

        # step_10(sample, agent_id, DST_ROOT)

        print('Done')
