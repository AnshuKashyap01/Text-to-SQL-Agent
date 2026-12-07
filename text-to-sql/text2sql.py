import re
import sqlite3
import sys
import time
import pathlib
import sqlglot
from sqlglot import exp

HERE = pathlib.Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
from common.llm import chat, SMALL, BIG

DB = HERE / "chinook.db"
BLOCKED = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.Command,
)


def connect():
    # Guardrail 1: Read-only connection
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


SCHEMA = "\n".join(
    r[0]
    for r in connect().execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL"
    )
)


def validate(sql):
    # Guardrail 2: AST validation via sqlglot
    trees = sqlglot.parse(sql, read="sqlite")
    if len(trees) != 1:
        raise ValueError("Only one statement is allowed.")
    tree = trees[0]
    if not isinstance(tree, exp.Query) or any(tree.find(t) for t in BLOCKED):
        raise ValueError("Only read queries are allowed.")
    if isinstance(tree, exp.Select) and not tree.args.get("limit"):
        tree = tree.limit(100)
    return tree.sql(dialect="sqlite")


def run(sql, seconds=3):
    # Guardrail 3: 3-second execution timeout
    con = connect()
    deadline = time.time() + seconds
    con.set_progress_handler(lambda: time.time() > deadline, 10_000)
    cur = con.execute(sql)
    return [d[0] for d in cur.description], cur.fetchall()


def ask_sql(question, model=SMALL):
    prompt = (
        f"SQLite schema:\n{SCHEMA}\n\n"
        f"Write ONE SQLite query that answers: {question}\n"
        "Return only the SQL."
    )
    sql = chat(model, [{"role": "user", "content": prompt}]).choices[0].message.content
    sql = re.sub(r"```(sql)?", "", sql).strip()
    return validate(sql)

def ask_and_run(question, model=SMALL, retries=1):
    messages = [
        {
            "role": "user",
            "content": (
                f"SQLite schema:\n{SCHEMA}\n\n"
                f"Write ONE SQLite query that answers: {question}\n"
                "Return only the SQL."
            ),
        }
    ]
    last_err = None
    for _ in range(retries + 1):
        sql = chat(model, messages).choices[0].message.content
        sql = re.sub(r"```(sql)?", "", sql).strip()
        try:
            clean_sql = validate(sql)
            cols, rows = run(clean_sql)
            return clean_sql, cols, rows
        except ValueError:
            # Never retry if a guardrail blocked a destructive/unsafe query
            raise
        except Exception as e:
            last_err = e
            messages.append({"role": "assistant", "content": sql})
            messages.append(
                {
                    "role": "user",
                    "content": f"That SQLite query failed with error: {e}\nFix it and return only the corrected SQL.",
                }
            )
    raise last_err


def answer(question, model=SMALL):
    sql, cols, rows = ask_and_run(question, model=model)
    msg = (
        f"Question: {question}\n"
        f"Columns: {cols}\n"
        f"Rows: {rows[:20]}\n"
        "Answer in one or two sentences."
    )
    return sql, chat(SMALL, [{"role": "user", "content": msg}]).choices[0].message.content


if __name__ == "__main__":
    sql, text = answer(sys.argv[1])
    print("SQL:\n", sql, "\n\nAnswer:\n", text)