import sqlite3
import json
from groq import Groq

# --- CONFIGURATION ---
GROQ_API_KEY = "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"
DB_PATH = "chinook.db"

client = Groq(api_key=GROQ_API_KEY)

def get_full_schema():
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
    response = client.chat.completions.create(
        messages=messages,
        model="llama-3.3-70b-versatile",
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)

def generate_natural_answer(user_question, sql_query, data):
    """
    Phase 4 Addition: Takes raw data and turns it into a sentence.
    """
    # If data is empty or None
    if not data or (len(data) == 1 and data[0][0] is None):
        return "I couldn't find any data matching your request."

    prompt = f"""
    You are a helpful data assistant.
    User Question: "{user_question}"
    SQL Query Used: "{sql_query}"
    Raw Data Result: {str(data[:10])} (truncated if too long)
    
    Task: summarize this data in a natural, friendly sentence.
    If it's a list, summarize the top items. 
    Do not mention 'SQL' or technical terms in the final answer.
    """
    
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="openai/gpt-oss-120b"
    )
    return response.choices[0].message.content

def solve_problem(user_question):
    schema = get_full_schema()
    
    # 1. REASONING STEP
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
        ai_response = get_ai_response(messages)
        sql_query = ai_response.get("sql")
        
        print(f"    Strategy: {ai_response.get('analysis')}")
        print(f"    SQL: {sql_query}")

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        try:
            cursor.execute(sql_query)
            results = cursor.fetchall()
            headers = [d[0] for d in cursor.description]
            conn.close()
            
            # 2. SUCCESS! Now translate to Natural Language
            print("    Query successful. Generating answer...")
            natural_answer = generate_natural_answer(user_question, sql_query, results)
            
            return {
                "success": True, 
                "sql": sql_query,
                "data": results,
                "answer": natural_answer
            }
            
        except Exception as e:
            # 3. SELF-CORRECTION STEP
            error_msg = str(e)
            print(f"    Error: {error_msg}")
            print("    Self-correcting...")
            
            messages.append({"role": "assistant", "content": json.dumps(ai_response)})
            messages.append({
                "role": "user", 
                "content": f"The previous query failed with this error: {error_msg}. Please fix the SQL."
            })
            
            attempt += 1
            conn.close()
    
    return {"success": False, "answer": "I tried several times but couldn't solve this query."}

# --- MAIN LOOP ---
if __name__ == "__main__":
    print("--- FINAL AI SQL AGENT ---")
    
    while True:
        question = input("\nAsk me anything: ")
        if question.lower() == "exit":
            break
            
        result = solve_problem(question)
        
        if result["success"]:
            print("\n" + "="*40)
            print(f" ANSWER: {result['answer']}")
            print("="*40)
            # Optional: Show raw data below if needed
            # print(f"Raw Data: {result['data']}")
        else:
            print(f" {result['answer']}")