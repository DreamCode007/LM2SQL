import sqlite3
import json
from groq import Groq

# --- CONFIGURATION ---
GROQ_API_KEY = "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" # <--- PASTE KEY HERE
DB_PATH = "chinook.db"

client = Groq(api_key=GROQ_API_KEY)

def get_schema_summary():
    """Returns ONLY the list of table names, not the full columns yet."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()
    return ", ".join(tables)

def get_full_schema():
    """Returns the full CREATE TABLE statements for the AI to understand relationships."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    schema_str = ""
    for table in tables:
        table_name = table[0]
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        
        # Format: TableName(Column1 Type, Column2 Type, ...)
        col_strs = [f"{col[1]} {col[2]}" for col in columns]
        schema_str += f"Table {table_name}: ({', '.join(col_strs)})\n"
            
    conn.close()
    return schema_str

def get_reasoning_response(user_question):
    schema = get_full_schema()
    
    # --- THE SYSTEM PROMPT (The "Brain") ---
    # We force the AI to return JSON so we can parse the SQL safely.
    system_prompt = f"""
    You are an advanced Data Analyst AI. You must follow a strict reasoning process.
    
    Database Schema:
    {schema}
    
    Your Goal:
    1. Analyze the user's question.
    2. Identify relevant tables and columns.
    3. Formulate a strategy (e.g., "Join Customer and Invoice tables...").
    4. Generate a valid SQLite SQL query.
    
    Output Format:
    You MUST return a valid JSON object with these keys:
    {{
        "analysis": "Brief explanation of the question intent",
        "strategy": "Step-by-step logic to solve it",
        "sql": "THE_SQL_QUERY_HERE"
    }}
    
    Constraints:
    - READ-ONLY queries only. No INSERT, UPDATE, DELETE, DROP.
    - If the user asks for a 'list' or 'show', limit results to 10 unless specified.
    """
    
    print("  Thinking (Analyzing schema & strategy)...")
    
    response = client.chat.completions.create(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_question}
        ],
        model="openai/gpt-oss-120b",
        response_format={"type": "json_object"} # Forces valid JSON output
    )
    
    return json.loads(response.choices[0].message.content)

def execute_query(sql_query):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(sql_query)
        results = cursor.fetchall()
        headers = [description[0] for description in cursor.description]
        return headers, results
    except Exception as e:
        return None, str(e)
    finally:
        conn.close()

# --- MAIN LOOP ---
if __name__ == "__main__":
    print("--- REASONING SQL ENGINE (Phase 2) ---")
    
    while True:
        question = input("\nAsk a complex question: ")
        if question.lower() == "exit":
            break
            
        try:
            # 1. Get the Plan & SQL
            ai_response = get_reasoning_response(question)
            
            # 2. Show the "Thinking" (Transparency)
            print("\n---  AI Reasoning ---")
            print(f"Analysis: {ai_response['analysis']}")
            print(f"Strategy: {ai_response['strategy']}")
            print(f"Generated SQL: {ai_response['sql']}")
            
            # 3. Execute
            print("\n---  Results ---")
            headers, data = execute_query(ai_response['sql'])
            
            if data is not None:
                # Print simplified table
                print(f"Found {len(data)} rows.")
                print(headers)
                for row in data[:5]: # Show first 5 rows only to keep it clean
                    print(row)
                if len(data) > 5: print("...")
            else:
                print(f"SQL Error: {headers}") # headers variable holds error message here
                
        except Exception as e:
            print(f"Critical Error: {e}")