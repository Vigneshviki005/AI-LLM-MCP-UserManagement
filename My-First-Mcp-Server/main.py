from datetime import datetime
from mcp.server.fastmcp import FastMCP
import psycopg2
import psycopg2.extras

# =========================
# CONFIGURATION
# =========================
DEFAULT_BALANCES = {"sick": 5, "vacation": 10, "parental": 0, "maternity": 0}
LEAVE_TYPES = ["sick", "vacation", "parental", "maternity"]

# =========================
# DB CONNECTION
# =========================
def get_db_connection():
    return psycopg2.connect(
        dbname="postgres",
        user="postgres",          # Change if needed
        password="Kvignesh005@",  # Change to your PostgreSQL password
        host="localhost",
        port="5432"
    )

# =========================
# MCP SERVER
# =========================
mcp = FastMCP("LeaveManagementSystem")

# =========================
# TOOLS
# =========================

@mcp.tool()
def load_leave_balances() -> dict:
    """Load all employees and their leave balances from DB."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cursor.execute("SELECT empname, sick, vacation, parental, maternity FROM empleavebalance")
    rows = cursor.fetchall()
    conn.close()

    balances = {}
    for row in rows:
        balances[row["empname"]] = {
            "sick": row["sick"],
            "vacation": row["vacation"],
            "parental": row["parental"],
            "maternity": row["maternity"]
        }
    return balances


@mcp.tool()
def add_new_employee(employee: str) -> str:
    """Add a new employee with default leave balances."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO empleavebalance (empname, sick, vacation, parental, maternity)
        VALUES (%s, %s, %s, %s, %s)
    """, (employee, DEFAULT_BALANCES["sick"], DEFAULT_BALANCES["vacation"],
          DEFAULT_BALANCES["parental"], DEFAULT_BALANCES["maternity"]))
    conn.commit()
    conn.close()
    return f"✅ Employee '{employee}' added with default leave balances."


@mcp.tool()
def update_leave_balance(employee: str, leave_type: str, new_balance: float) -> str:
    """Update leave balance for an employee."""
    if leave_type not in LEAVE_TYPES:
        return f"❌ Invalid leave type. Choose from {', '.join(LEAVE_TYPES)}."

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(f"UPDATE empleavebalance SET {leave_type} = %s WHERE empname = %s",
                   (new_balance, employee))
    conn.commit()
    conn.close()
    return f"✅ Updated {leave_type} balance for {employee} to {new_balance} days."


@mcp.tool()
def apply_leave(employee: str, leave_type: str, days: int, start_date: str) -> str:
    """Apply leave for an employee."""
    balances = load_leave_balances()

    if employee not in balances:
        add_new_employee(employee)
        balances = load_leave_balances()

    if leave_type not in LEAVE_TYPES:
        return f"❌ Invalid leave type. Choose from {', '.join(LEAVE_TYPES)}."

    if days <= 0:
        return "❌ Leave days must be greater than 0."

    if balances[employee][leave_type] >= days:
        new_balance = balances[employee][leave_type] - days
        update_leave_balance(employee, leave_type, new_balance)
        return (f"✅ {leave_type.capitalize()} leave approved for {employee} "
                f"({days} days starting {start_date}). Remaining: {new_balance} days.")
    else:
        return f"❌ Not enough {leave_type} leave balance. Current: {balances[employee][leave_type]} days."


@mcp.tool()
def get_leave_balance(employee: str) -> str:
    """Get leave balance for a specific employee."""
    balances = load_leave_balances()
    if employee not in balances:
        return f"❌ Employee '{employee}' not found."
    emp_balances = balances[employee]
    balance_str = ", ".join([f"{t}: {d} days" for t, d in emp_balances.items()])
    return f"{employee} has: {balance_str}."


@mcp.tool()
def list_all_employees() -> str:
    """List all employees and their leave balances."""
    balances = load_leave_balances()
    result = []
    for emp, b in balances.items():
        balance_str = ", ".join([f"{t}: {d} days" for t, d in b.items()])
        result.append(f"{emp} → {balance_str}")
    return "\n".join(result)


if __name__ == "__main__":
    mcp.run()
