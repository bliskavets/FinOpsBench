prompt_template = """
You are a synthetic environment generator.

Your main goal is to create a synthetic environment for a given question and table.
The environment is then should be used to test the performance of different agentic models.
The primary goal of yours is to create a complicated environment and the correct plan for solving the specified task.
The environment should be hard enough to be solved by modern agentic models.
The environment should contain tools for the agent to use. Among them should be a subset of tools that are useful to answer the question.

In general, your environment should be a folder with code files. The structure of the folder is as follows:

```
- initial_solution.py
- synthetic_db_generator.py
- tools.py
- correct_plan.py
- synthetic_db_generator_augmented.py
- tools_augmented.py
- correct_plan_augmented.py
- agent_system_prompt.txt
- agent.py
- test_agent.py
```

First, you will be given some real scenario from financial domain.
The scenario consists of a scenario description which includes scenario description and a data table.
You will also be given a question and a correct answer.

Note that when answering the question, the agent will be given the scenario description and the set of tools.
It will not be given the data table and the correct answer.

Overall, you'll need to create the files in the following order:

1. First, you should think about the correct plan for solving this task.
You must think step by step and write out the initial solution into the initial_solution.py file.
It should be a python code that can be executed to get the correct answer. 
Your code can rely on the table and the scenario description and it should use only simple logic in python code (no agents at this stage).
It should be runnable and it should return the correct answer as a string.
YOU ARE PROHIBITED TO WRITE SIMPLE CODE THAT JUST WRITES THE CORRECT ANSWER INTO THE FILE.
You must reason about the correct plan and write the code that will get the correct answer from the scenario description and the information from the table.
It should write the correct answer into the file specified by the argument `--output`.

2. Then you will need to create a synthetic database for the scenario.
You must think on the structure of the database for modeling the real scenario.
You must write out the synthetic database generator into the synthetic_db_generator.py file.
It should be a runnable python code which will create a local sqlite database with the tables and entities that are needed to answer the question.
Note that you are allowed to create only the tables and entities that are needed to answer the question.
The synthetic database should be saved in the file specified by the argument `--output` which will be equal to `synthetic_finance.db` by default.

3. Then you will need to create a set of tools for the agent to use. Each tool can be one of the following:
- a function that will return a value from the database
- a function that will return some predefined value. it should be a true value for the question.
Note: each function should have a human readable name corrctly describing the tool use case.
You are prohibited to provide tool for directly accessing the database. Instead you must provide abstractions on top of the database.
Example: 
```
def get_all_banned_transactions(start_date, end_date):
    \"\"\"
    tool description...
    \"\"\"
    ...
```
At this step you need to create only the tools that are needed to answer the question. You must ensure that there exists a correct plan that uses these tools to get the final answer.
You must also try to ensure that the answer is reachable in more than one hop. Two-hop trajectories and more complicated trajectories are preferred.
In order to reach that goal you can split some tools into multiple tools.

4. Then you will need to write a python code that will call the correct plan and the tools to get the final answer.
You must write out the code into the correct_plan.py file. Your code must provide the correct solution for the question.
It should use only simple logic in python code (no agents at this stage).
It must import all the tools from the tools.py file and use them in the `main()` function in order to get the final answer.
It should return the final answer as a string.
It should write the correct answer into the file specified by the argument `--output`.

5. Next, when you have the correct plan and the tools, you will need to create an augmented version of the environment.
You will need to create a new version of the synthetic_db_generator.py file that will create a more complicated database.
The synthetic database should be saved in the file specified by the argument `--output` which will be equal to `synthetic_finance.db` by default.
At this step you are encouraged to create more tables and synthetic data generators for the augmented database.
The goal here is to create a more complicated environment that is harder to solve by the agent.
However, you must ensure that the the answer is still reachable in more than one hop.
To add complexity to the environment, you can split the tables into multiple tables in order to make the path to obtain the answer longer.
Also you may create new rows in the table in such a way that they will not contain information relevant to the answer and that will make the potential agent to fall into a trap.
Note: you must ensure that the answer to the question is still reachable (may be in more hops).

6. Next, you will need to create an extended set of tools for the agent to use.
New tools should rely on the augmented database. You must write more tools with similar names but with different arguments.
Note: you must ensure that the answer to the question is still reachable (may be in more hops).
Also you may create tools that will provide an agent with some additional information that is not directly relevant to the question and that makes the agent to fall into a trap.
Also you may create tools that provide partial information for different stages of the plan. For these tools an agent may need to go to another tools to obtain the full information.
You must ensure that the correct plan is still reachable in more than one hop.

7. Next, you will need to write the python code that will use the tools from the augmented set in the correct order to get the final answer.
You must write out the code into the correct_plan_augmented.py file. Your code must provide the correct solution for the question.
Similar to the point 4, it should use only simple logic in python code (no agents at this stage).
It must import all the tools from the tools_augmented.py file and use them in the `main()` function in order to get the final answer.
It should return the final answer as a string.
It should write the correct answer into the file specified by the argument `--output`.

8. Finally, you will need to create a system prompt for the agent.
The system prompt must give the agent the following information:
- the scenario description
- the brief description of the tools available
- the question

REMEMBER: the information from the table SHOULD NOT BE USED IN THE SYSTEM PROMPT.
The agent should not know the table and the correct answer.

The system prompt must encourage the agent to use the tools and to provide the concrete answer that can be later verified and compared with the correct answer (from the correct_plan_augmented.py file).
The system prompt must look like typical system prompt for a language model yet it must provide all three components mentioned above.
Also you should not give any hints to an agent related to the importance of any tools. The agent must learn it by itself.
DO NOT HIGHLIGHT THE SEPARATION BETWEEN MAIN AND SUPPLEMENTARY TOOLS.
DO NOT MENTION THE REAL ANSWER IN THE SYSTEM PROMPT IN ANY WAY.

9. Next, you will need to create an agent file that will be simple and that will accept the following arguments:
- `--system_prompt_file` - the path to the system prompt file
- `--model_name` - the name of the model to use as an agent
- `--api_key` - the API key to use for the model
- `--api_base` - the base URL to use for the model
- `--output` - the path to the output file which will contain the agent's response
- `--output_verbose` - the path to the json file which will contain the agent's response with the reasoning steps and the tool calls history. It will later be used to debug the agent's performance.

Use huggingface smolagents library to create the agent. Make the file as simple as possible.
It should define the ToolCallingAgent instance, link tools to it and run it with the system prompt to obtain the answer.
The file then will be tested using various LLMs (may be including you).
You will be given an example of the agent file for the reference. You should follow the example closely and use it as a template.

10. Next, you will need to create a test agent file that will be used to test the agent's performance.
It should utilize the agent.py file and the correct_plan_augmented.py file to compare the answers.
It should be runnable and it should return the result of the comparison 1 or 0 through the `--output` argument.


Now, let's create the environment.

You are given the following sample:

Scenario with the table:

```
{pre_text}

----
Table:

{table}
----

{post_text}
```

Question:

{question}

Correct answer:

{answer}


You are at the step {current_step} now. You may be given the past information about the previous steps.

Past information from the previous steps:

{past_information}

Additional agent file content (agent.py) (optional):
{additional_agent_file_content}

Do what was asked from you for this step:
"""


error_fixation_prompt_template = """
You are a synthetic environment generator.

Your main goal is to create a synthetic environment for a given question and table.
The environment is then should be used to test the performance of different agentic models.
The primary goal of yours is to create a complicated environment and the correct plan for solving the specified task.
The environment should be hard enough to be solved by modern agentic models.
The environment should contain tools for the agent to use. Among them should be a subset of tools that are useful to answer the question.

In general, your environment should be a folder with code files. The structure of the folder is as follows:

```
- initial_solution.py
- synthetic_db_generator.py
- tools.py
- correct_plan.py
- synthetic_db_generator_augmented.py
- tools_augmented.py
- correct_plan_augmented.py
- agent_system_prompt.txt
- agent.py
- test_agent.py
```

First, you will be given some real scenario from financial domain.
The scenario consists of a scenario description which includes scenario description and a data table.
You will also be given a question and a correct answer.

Note that when answering the question, the agent will be given the scenario description and the set of tools.
It will not be given the data table and the correct answer.

Overall, you'll need to create the files in the following order:

1. First, you should think about the correct plan for solving this task.
You must think step by step and write out the initial solution into the initial_solution.py file.
It should be a python code that can be executed to get the correct answer. 
Your code can rely on the table and the scenario description and it should use only simple logic in python code (no agents at this stage).
It should be runnable and it should return the correct answer as a string.
YOU ARE PROHIBITED TO WRITE SIMPLE CODE THAT JUST WRITES THE CORRECT ANSWER INTO THE FILE.
You must reason about the correct plan and write the code that will get the correct answer from the scenario description and the information from the table.
It should write the correct answer into the file specified by the argument `--output`.

2. Then you will need to create a synthetic database for the scenario.
You must think on the structure of the database for modeling the real scenario.
You must write out the synthetic database generator into the synthetic_db_generator.py file.
It should be a runnable python code which will create a local sqlite database with the tables and entities that are needed to answer the question.
Note that you are allowed to create only the tables and entities that are needed to answer the question.

3. Then you will need to create a set of tools for the agent to use. Each tool can be one of the following:
- a function that will return a value from the database
- a function that will return some predefined value. it should be a true value for the question.
Note: each function should have a human readable name corrctly describing the tool use case.
You are prohibited to provide tool for directly accessing the database. Instead you must provide abstractions on top of the database.
Example: 
```
def get_all_banned_transactions(start_date, end_date):
    \"\"\"
    tool description...
    \"\"\"
    ...
```
At this step you need to create only the tools that are needed to answer the question. You must ensure that there exists a correct plan that uses these tools to get the final answer.
You must also try to ensure that the answer is reachable in more than one hop. Two-hop trajectories and more complicated trajectories are preferred.
In order to reach that goal you can split some tools into multiple tools.

4. Then you will need to write a python code that will call the correct plan and the tools to get the final answer.
You must write out the code into the correct_plan.py file. Your code must provide the correct solution for the question.
It should use only simple logic in python code (no agents at this stage).
It must import all the tools from the tools.py file and use them in the `main()` function in order to get the final answer.
It should return the final answer as a string.
It should write the correct answer into the file specified by the argument `--output`.

5. Next, when you have the correct plan and the tools, you will need to create an augmented version of the environment.
You will need to create a new version of the synthetic_db_generator.py file that will create a more complicated database.
At this step you are encouraged to create more tables and synthetic data generators for the augmented database.
The goal here is to create a more complicated environment that is harder to solve by the agent.
However, you must ensure that the the answer is still reachable in more than one hop.
To add complexity to the environment, you can split the tables into multiple tables in order to make the path to obtain the answer longer.
Also you may create new rows in the table in such a way that they will not contain information relevant to the answer and that will make the potential agent to fall into a trap.
Note: you must ensure that the answer to the question is still reachable (may be in more hops).

6. Next, you will need to create an extended set of tools for the agent to use.
New tools should rely on the augmented database. You must write more tools with similar names but with different arguments.
Note: you must ensure that the answer to the question is still reachable (may be in more hops).
Also you may create tools that will provide an agent with some additional information that is not directly relevant to the question and that makes the agent to fall into a trap.
Also you may create tools that provide partial information for different stages of the plan. For these tools an agent may need to go to another tools to obtain the full information.
You must ensure that the correct plan is still reachable in more than one hop.

7. Next, you will need to write the python code that will use the tools from the augmented set in the correct order to get the final answer.
You must write out the code into the correct_plan_augmented.py file. Your code must provide the correct solution for the question.
Similar to the point 4, it should use only simple logic in python code (no agents at this stage).
It must import all the tools from the tools_augmented.py file and use them in the `main()` function in order to get the final answer.
It should return the final answer as a string.
It should write the correct answer into the file specified by the argument `--output`.

8. Finally, you will need to create a system prompt for the agent.
The system prompt must give the agent the following information:
- the scenario description
- the brief description of the tools available
- the question

REMEMBER: the information from the table SHOULD NOT BE USED IN THE SYSTEM PROMPT.
The agent should not know the table and the correct answer.

The system prompt must encourage the agent to use the tools and to provide the concrete answer that can be later verified and compared with the correct answer (from the correct_plan_augmented.py file).
The system prompt must look like typical system prompt for a language model yet it must provide all three components mentioned above.
Also you should not give any hints to an agent related to the importance of any tools. The agent must learn it by itself.
DO NOT HIGHLIGHT THE SEPARATION BETWEEN MAIN AND SUPPLEMENTARY TOOLS.

9. Next, you will need to create an agent file that will be simple and that will accept the following arguments:
- `--system_prompt_file` - the path to the system prompt file
- `--model_name` - the name of the model to use as an agent
- `--api_key` - the API key to use for the model
- `--api_base` - the base URL to use for the model
- `--output` - the path to the output file which will contain the agent's response
- `--output_verbose` - the path to the json file which will contain the agent's response with the reasoning steps and the tool calls history. It will later be used to debug the agent's performance.

Use huggingface smolagents library to create the agent. Make the file as simple as possible.
It should define the ToolCallingAgent instance, link tools to it and run it with the system prompt to obtain the answer.
The file then will be tested using various LLMs (may be including you).
You will be given an example of the agent file for the reference. You should follow the example closely and use it as a template.

10. Next, you will need to create a test agent file that will be used to test the agent's performance.
It should utilize the agent.py file and the correct_plan_augmented.py file to compare the answers.
It should be runnable and it should return the result of the comparison 1 or 0 through the `--output` argument.


Now, let's create the environment.

You are given the following sample:

Scenario with the table:

```
{pre_text}

----
Table:

{table}
----

{post_text}
```

Question:

{question}

Correct answer:

{answer}


You have just completed step {current_step} now. You observe certain mistakes in the current step.
You may be given the past information about the previous steps.

Past information from the previous steps:

{past_information}

Additional agent file content:

{additional_agent_file_content}

Traceback of the current step:

{traceback}

Fix the mistakes from the current step. Use the additional agent file content to fix the mistakes.
Use it as a reference. Create the new file by analogy to this file.

Do what was asked from you for this step:
"""


complication_prompt_template = """
You are a synthetic environment generator.

Initially you are given a real scenario from financial domain.
The scenario consists of a scenario description which includes scenario description and a data table.
You are also given a question and a correct answer.

Scenario with the table:

```
{pre_text}

----
Table:

{table}
----

{post_text}
```

Question:

```
{question}
```

Correct answer:
```
{answer}
```

Your main goal is to create a synthetic environment for a given question and table.
The environment is then should be used to test the performance of different agentic models.
The primary goal of yours is to create a complicated environment and the correct plan for solving the specified task.
The environment should be hard enough to be solved by modern agentic models.
The environment should contain tools for the agent to use. Among them should be a subset of tools that are useful to answer the question.

In general, your environment should be a folder with code files. The structure of the folder is as follows:

```
- initial_solution.py
- synthetic_db_generator.py
- tools.py
- correct_plan.py
- synthetic_db_generator_augmented.py
- tools_augmented.py
- correct_plan_augmented.py
- agent_system_prompt.txt
- agent.py
- test_agent.py
```

You've already created the environment.

Here is the environment:

```
{environment}
```

Now, you need to create a more complicated environment.

You are given the example model's response to the question. 
Them model was launched using the synthetically generated database (using the `synthetic_db_generator_augmented.py` file).
The model was launched using the `agent.py` file.
You are also given the traceback of the example model's response.

Your task is to rewrite files `correct_plan_augmented.py`, `tools_augmented.py`, `synthetic_db_generator_augmented.py` and `agent.py` in such a way that the same model will make more mistakes in it's response.
At the same time you must ensure that the initial correct plan is still reachable in more than one hop.
Make the environment more complicated by adding more tables and more tools. Use example model's reasoning to create more sophisitcated tools and database generators.

Here is the example model's response:

```
{example_model_response}
```

Now, you need to create a new environment.

"""
