import os
from langchain_groq import ChatGroq
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
import pandas as pd

def ask_dataframe(df: pd.DataFrame, question: str) -> str:
    groq_api_key = os.environ.get("GROQ_API_KEY")
    if not groq_api_key:
        return "Error: GROQ_API_KEY is not set in the environment variables."

    llm = ChatGroq(
        temperature=0,
        model_name="llama-3.3-70b-versatile",
        api_key=groq_api_key
    )

    df_agent = df.copy()
    for col in df_agent.columns:
        if pd.api.types.is_datetime64_any_dtype(df_agent[col]):
            df_agent[col] = df_agent[col].dt.strftime('%Y-%m-%d')

    agent = create_pandas_dataframe_agent(
        llm,
        df_agent,
        verbose=True,
        allow_dangerous_code=True,
        max_iterations=15,
        handle_parsing_errors=True,
        agent_type="tool-calling",
        return_intermediate_steps=True  
    )

    columns = list(df.columns)
    prompt = (
        f"The dataframe has the following columns: {columns}\n\n"
        f"User Question: {question}\n\n"
        f"CRITICAL RULES - YOU MUST FOLLOW THESE EXACTLY:\n"
        f"1. ALWAYS query the full dataframe `df`. NEVER use `df.head()` to filter or search data.\n"
        f"2. NEVER summarize or count results. ALWAYS return the full data.\n"
        f"3. For ANY question asking for a list, rows, or records: you MUST print the actual rows using `.to_markdown(index=False)`.\n"
        f"4. For ANY question asking for aggregations or percentages: you MUST print the resulting dataframe using `.to_markdown(index=False)`.\n"
        f"5. Your final answer MUST be the raw markdown table string itself, copied exactly from the print output.\n"
        f"6. After the table, you may add ONE line of insight. Nothing else.\n"
        f"7. DO NOT describe what you did. DO NOT explain the code. Just the table, then one insight line."
    )

    try:
        response = agent.invoke({"input": prompt})
        
        final_output = response.get("output", "")
        intermediate_steps = response.get("intermediate_steps", [])

        """
        here it walks through all intermediate steps and collects every table found 
        this was done because for some reason it wasnt displaying table results but instead
        was only displaying the final summary the langchain agent gives
        """
        all_tables = []
        for step in intermediate_steps:
            # Each step is a tuple of (agent action, observation)
            if isinstance(step, tuple) and len(step) == 2:
                observation = str(step[1])
                """
                tables in terminal have | and --- characters, if both present then we can conclude that
                yes it is a table, append it to the list
                """
                if "|" in observation and "---" in observation:
                    all_tables.append(observation.strip())

        output_has_table = "|" in final_output and "---" in final_output
        
        if not output_has_table and all_tables:
            # use the last table found because that is the final result
            best_table = all_tables[-1]
            # strip the output if it's just a summary sentence
            insight = final_output.strip()
            final_output = best_table + "\n\n" + insight

        return final_output

    except Exception as e:
        return f"An error occurred while analyzing the data: {str(e)}"