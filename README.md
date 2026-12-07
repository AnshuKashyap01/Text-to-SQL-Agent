# Text-to-SQL Agent with Guardrails & Evaluation Suite

A natural-language SQL agent backed by SQLite (`chinook.db`, 11 tables) with a 3-layer safety pipeline, self-correction retry loop, and a 30-question execution-accuracy benchmark.

## Architecture
1. **Schema Injection:** Dynamically extracts live `CREATE TABLE` DDL from `sqlite_master` and injects it into the prompt.
2. **Two-Stage Pipeline:** Routes SQL generation and natural-language summarization through configurable LLM tiers (`openai/gpt-oss-120b` / `openai/gpt-oss-20b` via Groq's OpenAI-compatible API).
3. **Self-Correction Loop:** If SQLite raises a syntax or execution error, the agent feeds the error back to the LLM once to repair the query. Guardrail `ValueError` exceptions immediately halt execution and are never retried.

## 3-Layer Guardrails
* **Engine-Level Read-Only (`mode=ro`):** Opens SQLite in URI read-only mode so write operations fail at the database level.
* **AST Validation (`sqlglot`):** Parses generated SQL into an Abstract Syntax Tree before execution, blocking multi-statement queries and all write/DDL nodes (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `ALTER`, `COMMAND`), and auto-injecting `LIMIT 100` if missing.
* **Execution Timeout:** Uses SQLite's `set_progress_handler` to abort queries exceeding 3 seconds.

## Benchmark & Security Results
Evaluated via `eval.py` using **execution accuracy** (normalized result-set matching against gold SQL) across 30 queries (10 single-table, 10 multi-join, 10 aggregation/date/ranking) and 5 adversarial destructive prompts (`test_guardrails.py`).

| Model | Role | Execution Accuracy | Guardrails Blocked |
| :--- | :--- | :--- | :--- |
| `openai/gpt-oss-120b` | `BIG` (Baseline) | **30/30 (100%)** | **5/5 (100%)** |
| `openai/gpt-oss-20b` | `SMALL` (Optimized) | **30/30 (100%)** | **5/5 (100%)** |

> Matching the 120B model's 100% execution accuracy with a 6x smaller 20B model reduces inference latency and cost without sacrificing reliability.

## Quickstart
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure .env
# LLM_API_KEY=your_groq_key
# LLM_BASE_URL=[https://api.groq.com/openai/v1](https://api.groq.com/openai/v1)

# 3. Ask a question
python text-to-sql/text2sql.py "Which country's customers spent the most?"

# 4. Run benchmarks & guardrail tests
python text-to-sql/eval.py
python text-to-sql/test_guardrails.py