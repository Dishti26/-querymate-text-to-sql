
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("Groq API key not found. Check your .env file.")

client = Groq(api_key=api_key)


def generate_response(prompt):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content


def generate_sql(question, schema):
    prompt = f"""
You are an expert SQLite query generator.

DATABASE SCHEMA:
{schema}

USER QUESTION:
{question}

INSTRUCTIONS:
1. Generate a valid SQLite SELECT query.
2. Use only the table and column names in the schema.
3. Do not generate INSERT, UPDATE, DELETE, DROP, ALTER, or other modifying commands.
4. Return only the SQL query.
5. Do not include Markdown code fences or explanations.
"""

    return generate_response(prompt)


def generate_explanation(question, sql_query, query_results):
    """Generate a simple-English explanation of SQL query results."""

    if query_results.empty:
        results_text = "No matching records were found."
    else:
        results_text = query_results.head(10).to_string(index=False)

    prompt = f"""
You are a professional data analyst.

Explain the results of the user's data query in simple English.

USER QUESTION:
{question}

GENERATED SQL:
{sql_query}

QUERY RESULTS:
{results_text}

INSTRUCTIONS:
1. Explain what the results mean.
2. Highlight important findings.
3. Mention the highest or lowest values when relevant.
4. Use the actual values from the results.
5. Do not invent information.
6. Keep the explanation concise and easy to understand.
7. If the results are empty, explain that no matching records were found.
8. Do not assume a currency such as dollars or rupees unless the dataset explicitly identifies it.
9. If the currency is not specified, report the numerical amount without naming a currency.
"""

    return generate_response(prompt)