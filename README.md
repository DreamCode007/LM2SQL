# LM2SQL

**LM2SQL** is a Python-based Natural Language ➜ SQL translation system that uses Language Model-driven bots to generate SQL queries from plain English questions. Intended as a research / demo project, it includes different bot strategies (naive, reasoning, self-correcting) and a final driver to run the best system.

This repository includes sample relational databases (`chinook.db`, `northwind.db`) and modular components to explore, evaluate, and extend language model-based SQL generation.

##  Features

-  **Multiple Bot Strategies** – compares different approaches:
  - `naive_bot.py` – baseline text-to-SQL (simple prompts/heuristics)
  - `reasoning_bot.py` – enhanced with reasoning steps
  - `self_correct_bot.py` – iterative self-correction after initial generation
-  **Final System Runner** – orchestrates the best bots and executes queries (`final_system.py`)
-  **Application Entrypoint** – CLI/web interface starter (`app.py`)
-  **Model Verification** – model loading/check utilities (`chek_model.py`)
-  **Sample Data** – includes two popular demo DBs:
  - `chinook.db` — music store database  
  - `northwind.db` — classic sample business database

> *Note:* This project expects a Python environment with LLM or prompt-based SQL generation libraries configured.


##  Motivation

Text-to-SQL (or NL2SQL) enables non-technical users to interact with structured databases using natural language. Recent advancements in large language models (LLMs) make it possible to generate accurate SQL queries from plain English questions. This project explores different strategies for guiding LLMs towards correct SQL outputs and validating them against real databases. :contentReference[oaicite:0]{index=0}

##  Prerequisites

Before running the system, make sure you have:

- Python 3.8+
- Installed dependencies (LLM wrappers / SQL engines)
- Access to a language model (OpenAI API, local LLM, or other provider)

Example installation (update based on your model choice):

```bash
git clone https://github.com/DreamCode007/LM2SQL.git
cd LM2SQL
python3 -m venv venv
source venv/bin/activate
pip install grok
pip install streamlit
pip install sqlite3
pip install sqlglot
```
🛠️ How It Works
1. Load & Verify Model

  Use chek_model.py to load your LLM or model backend. This script should handle API keys, model validation, and basic prompt testing.

2. Generate SQL via a Bot

    Each bot module exposes a function like:
    
    from naive_bot import generate_sql
    ```bash
    query = generate_sql("List all customers with orders in 2025")
    ```
    
    Bots use different prompting strategies:
    
    Naive: simple prompt → SQL generation
    
    Reasoning: structured prompts with intermediate reasoning steps
    
    Self-correct: refine based on errors or execution feedback
    
    3. Execute Generated SQL

    The final_system.py script orchestrates:
    
    receiving natural language input
    
    selecting a bot strategy
    
    generating SQL
    
    executing the SQL against chinook.db or northwind.db
    
    returning results
    

