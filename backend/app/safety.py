import sqlglot
from sqlglot import exp

BLOCKED_FUNCS = {"sleep", "benchmark", "load_file", "get_lock", "release_lock", "sys_exec", "uuid"}

class UnsafeSQL(ValueError):
    pass

def validate(sql: str, tables: set[str], max_rows: int) -> str:
    """Allow exactly one SELECT over known tables; return it with an enforced LIMIT."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="mysql") if s]
    except sqlglot.errors.ParseError as exc:
        raise UnsafeSQL("The SQL could not be parsed.") from exc
    if len(statements) != 1:
        raise UnsafeSQL("Exactly one statement is allowed.")
    tree = statements[0]
    if not isinstance(tree, exp.Select | exp.Union | exp.Subquery | exp.With):
        raise UnsafeSQL("Only SELECT queries are allowed.")
    forbidden = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Command, exp.Into, exp.Lock)
    if tree.find(*forbidden):
        raise UnsafeSQL("Only read-only queries are allowed.")
    ctes = {c.alias.lower() for c in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        if table.db or (table.name.lower() not in tables | ctes):
            raise UnsafeSQL(f"Table not allowed: {table.name}")
    for fn in tree.find_all(exp.Func, exp.Anonymous):
        name = (fn.name if isinstance(fn, exp.Anonymous) else fn.sql_name()).lower()
        if name in BLOCKED_FUNCS:
            raise UnsafeSQL(f"Function not allowed: {name}")
    limit = tree.args.get("limit")
    if not (limit and isinstance(limit.expression, exp.Literal) and int(limit.expression.name) <= max_rows):
        tree = tree.limit(max_rows)
    return tree.sql(dialect="mysql")
