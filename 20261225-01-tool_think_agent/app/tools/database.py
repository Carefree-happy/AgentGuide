
from sqlalchemy import create_engine, text
from langchain_core.tools import tool
import sqlglot
from sqlglot import exp

engine = create_engine("sqlite:///agent_demo.db")


def init_database():
    """初始化用户表和测试数据。"""
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name VARCHAR(50),
                age INTEGER,
                city VARCHAR(50)
            )
        """))

        count = conn.execute(
            text("SELECT COUNT(*) FROM users")
        ).scalar_one()

        if count == 0:
            conn.execute(text("""
                INSERT INTO users (name, age, city)
                VALUES
                    ('张三', 25, '上海'),
                    ('李四', 30, '北京'),
                    ('王五', 22, '深圳')
            """))


def validate_sql(sql: str) -> bool:
    """只允许执行单条 SELECT 查询。"""
    try:
        statements = sqlglot.parse(sql, read="sqlite")

        # 必须只有一条 SQL
        if len(statements) != 1 or statements[0] is None:
            return False

        # 只允许 SELECT
        if not isinstance(statements[0], exp.Select):
            return False

        return True

    except sqlglot.errors.ParseError:
        return False


@tool
def query_database(sql: str) -> str:
    """执行只读 SQL 查询，查询数据库中的用户信息。"""

    if not validate_sql(sql):
        return "错误：只允许执行单条 SELECT 查询。"

    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            rows = [dict(row) for row in result.mappings().all()]

            truncated = len(rows) > 100
            rows = rows[:100]

            response = {
                "data": rows,
                "count": len(rows),
                "truncated": truncated,
            }
            return str(response)

    except Exception as e:
        return f"数据库查询失败：{e}"


if __name__ == "__main__":
    init_database()

    test_sql = [
        "SELECT * FROM users",
        "DELETE FROM users",
        "DROP TABLE users",
        "SELECT * FROM users; DROP TABLE users",
    ]

    for sql in test_sql:
        print(f"\nSQL: {sql}")
        print(f"是否允许: {validate_sql(sql)}")

# PYTHONPATH=. uv run python app/tools/database.py