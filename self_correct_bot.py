import sqlite3
import json
from groq import Groq

# --- CONFIGURATION ---
GROQ_API_KEY = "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"
DB_PATH = "chinook.db"

client = Groq(api_key=GROQ_API_KEY)

def get_full_schema():
    """Returns the full CREATE TABLE statements."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    schema_str = ""
    for table in tables:
        table_name = table[0]
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        col_strs = [f"{col[1]} {col[2]}" for col in columns]
        schema_str += f"Table {table_name}: ({', '.join(col_strs)})\n"
    conn.close()
    return schema_str

def get_ai_response(messages):
    """Helper to call Groq API with conversation history."""
    response = client.chat.completions.create(
        messages=messages,
        model="openai/gpt-oss-120b",
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)

def solve_with_correction(user_question):
    schema = get_full_schema()
    
    # 1. Initial Prompt
    system_prompt = f"""
    You are an SQL expert. Given the database schema, generate a valid SQLite query.
    Schema:
    {schema}
    
    Output JSON format: {{ "analysis": "...", "sql": "..." }}
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_question}
    ]

    max_retries = 3
    attempt = 0
    
    print(f"\n Processing: '{user_question}'")

    while attempt < max_retries:
        # Get AI Plan & SQL
        ai_response = get_ai_response(messages)
        sql_query = ai_response.get("sql")
        
        print(f"\n   Attempt {attempt+1}:")
        print(f"    Generated SQL: {sql_query}")

        # Try to Execute
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        try:
            cursor.execute(sql_query)
            results = cursor.fetchall()
            headers = [d[0] for d in cursor.description]
            conn.close()
            
            # SUCCESS! Return data
            return {
                "success": True, 
                "headers": headers, 
                "data": results, 
                "sql": sql_query,
                "retries": attempt
            }
            
        except Exception as e:
            # FAILURE! Feed error back to AI
            error_msg = str(e)
            print(f"    Error: {error_msg}")
            print("    Self-correcting...")
            
            # Add the error to the conversation history so AI knows what went wrong
            messages.append({"role": "assistant", "content": json.dumps(ai_response)})
            messages.append({
                "role": "user", 
                "content": f"The previous query failed with this error: {error_msg}. Please fix the SQL."
            })
            
            attempt += 1
            conn.close()
    
    return {"success": False, "error": "Max retries reached"}

# --- MAIN LOOP ---
if __name__ == "__main__":
    print("--- SELF-CORRECTING SQL ENGINE (Phase 3) ---")
    
    while True:
        question = input("\nAsk a tricky question: ")
        if question.lower() == "exit":
            break
            
        result = solve_with_correction(question)
        
        if result["success"]:
            print(f"\n Success after {result['retries']} retries!")
            print(f"Final SQL: {result['sql']}")
            print("-" * 30)
            print(result['headers'])
            for row in result['data'][:5]:
                print(row)
        else:
            print("\n Failed to solve query.")