import streamlit as st
import sqlite3
import json
from groq import Groq

# --- PAGE SETUP ---
st.set_page_config(page_title="LogicSQL Agent", page_icon="<>")

st.title(" LogicSQL: The Thinking Database Agent")
st.markdown("""
Ask questions about your data in plain English. 
This agent **reasons** about your schema before answering.
""")

# --- SIDEBAR (Configuration) ---
with st.sidebar:
    st.header("⚙️ Settings")
    # You can hardcode the key here or paste it in the browser for security
    api_key = st.text_input("Enter Groq API Key", type="password")
    st.info("Using Model: llama-3.3-70b-versatile")
    st.markdown("---")
    st.caption("Built for the SQL Hackathon")

# --- CONSTANTS ---
DB_PATH = "northwind.db"

# --- FUNCTIONS (Same logic as previous script) ---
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

def get_ai_response(client, messages):
    response = client.chat.completions.create(
        messages=messages,
        model="llama-3.3-70b-versatile",
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)

def generate_natural_answer(client, user_question, sql_query, data):
    if not data or (len(data) == 1 and data[0][0] is None):
        return "I couldn't find any data matching your request."

    prompt = f"""
    You are a helpful data assistant.
    User Question: "{user_question}"
    SQL Query Used: "{sql_query}"
    Raw Data Result: {str(data[:10])}
    
    Task: summarize this data in a natural, friendly sentence.
    """
    
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.3-70b-versatile"
    )
    return response.choices[0].message.content

# --- MAIN APP LOGIC ---

# Check if API Key is provided
if not api_key:
    st.warning(" Please enter your Groq API Key in the sidebar to start.")
    st.stop()

client = Groq(api_key=api_key)

# Chat Interface
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! I am ready to query your database. Ask me anything!"}]

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if prompt := st.chat_input("Ex: Which artist has the most albums?"):
    # 1. Add user message to chat
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. AI Processing
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown(" **Reasoning...**")
        
        try:
            schema = get_full_schema()
            
            # --- REASONING STEP ---
            system_prompt = f"""
            You are an SQL expert. Given the database schema, generate a valid SQLite query.
            Schema: {schema}
            Output JSON format: {{ "analysis": "...", "sql": "..." }}
            """
            
            messages_payload = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]

            # Attempt Loop (Simple version for UI)
            ai_response = get_ai_response(client, messages_payload)
            sql_query = ai_response.get("sql")
            analysis = ai_response.get("analysis")
            
            # Show the "Thinking" (Transparency Feature)
            with st.expander(" See AI Reasoning & SQL"):
                st.write(f"**Strategy:** {analysis}")
                st.code(sql_query, language="sql")

            # Execute SQL
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute(sql_query)
            results = cursor.fetchall()
            conn.close()

            # Generate Answer
            final_answer = generate_natural_answer(client, prompt, sql_query, results)
            
            message_placeholder.markdown(final_answer)
            
            # Save interaction
            st.session_state.messages.append({"role": "assistant", "content": final_answer})

        except Exception as e:
            error_msg = f"❌ I encountered an error: {e}"
            message_placeholder.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})