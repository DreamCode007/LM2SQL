import sqlite3
import os
from groq import Groq

GROQ_API_KEY = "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"
DB_PATH = "chinook.db"

# Configure the Groq Client
client = Groq(api_key=GROQ_API_KEY)

def get_schema_representation():
    """Gets the table names and creates a text description of the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    schema_str = "Database Schema:\n"
    for table in tables:
        table_name = table[0]
        schema_str += f"- Table: {table_name}\n"
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        for col in columns:
            schema_str += f"  - {col[1]} ({col[2]})\n"
            
    conn.close()
    return schema_str

def ask_naive_bot(user_question):
    schema = get_schema_representation()
    
    # 1. Construct the Prompt
    prompt = f"""
    You are an expert SQL assistant.
    Here is the database schema:
    {schema}
    
    User Question: {user_question}
    
    Return ONLY the SQL query. Do not add markdown like ```sql. Do not add explanations.
    """
    
    print("Thinking...")
    
    # 2. Get Response from Groq
    # We use Llama3-70b because it is smart enough for SQL
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model="openai/gpt-oss-120b", 
    )
    
    sql_query = chat_completion.choices[0].message.content.strip().replace("```sql", "").replace("```", "")
    print(f"Generated SQL: {sql_query}")
    
   
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(sql_query)
        results = cursor.fetchall()
        print("\nResults:")
        for row in results:
            print(row)
    except Exception as e:
        print(f"\nERROR: The query failed! Reason: {e}")
    finally:
        conn.close()

# --- MAIN LOOP ---
if __name__ == "__main__":
    print("--- NAIVE SQL BOT (Groq Edition) ---")
    while True:
        question = input("\nAsk a question: ")
        if question.lower() == "exit":
            break
        ask_naive_bot(question)