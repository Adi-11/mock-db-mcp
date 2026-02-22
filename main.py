"""Simple MCP Server with Mock Database

This MCP server demonstrates key MCP concepts using a mock in-memory database:
- Resources: Expose database schemas
- Tools: Query and analyze data
- Prompts: Guide data analysis tasks

Perfect for learning and prototyping!
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.session import ServerSession
from pydantic import BaseModel, Field


# ==============================================================================
# MOCK DATABASE
# ==============================================================================

# Mock database tables
MOCK_TABLES = {
    "users": {
        "columns": ["id", "name", "email", "age"],
        "data": [
            {"id": 1, "name": "Alice Johnson", "email": "alice@example.com", "age": 28},
            {"id": 2, "name": "Bob Smith", "email": "bob@example.com", "age": 35},
            {"id": 3, "name": "Carol White", "email": "carol@example.com", "age": 31},
            {"id": 4, "name": "David Brown", "email": "david@example.com", "age": 42},
        ]
    },
    "products": {
        "columns": ["id", "name", "price", "stock"],
        "data": [
            {"id": 1, "name": "Laptop", "price": 999.99, "stock": 5},
            {"id": 2, "name": "Mouse", "price": 25.99, "stock": 50},
            {"id": 3, "name": "Keyboard", "price": 79.99, "stock": 30},
            {"id": 4, "name": "Monitor", "price": 349.99, "stock": 12},
        ]
    },
    "orders": {
        "columns": ["id", "user_id", "product_id", "quantity", "total"],
        "data": [
            {"id": 1, "user_id": 1, "product_id": 1, "quantity": 1, "total": 999.99},
            {"id": 2, "user_id": 2, "product_id": 2, "quantity": 2, "total": 51.98},
            {"id": 3, "user_id": 1, "product_id": 3, "quantity": 1, "total": 79.99},
            {"id": 4, "user_id": 3, "product_id": 4, "quantity": 1, "total": 349.99},
            {"id": 5, "user_id": 2, "product_id": 1, "quantity": 1, "total": 999.99},
        ]
    }
}


@dataclass
class Table:
    """Represents a database table."""
    name: str
    columns: list[str]
    data: list[dict[str, Any]]


def get_mock_tables() -> list[Table]:
    """Get all mock tables."""
    tables = []
    for table_name, table_info in MOCK_TABLES.items():
        tables.append(Table(
            name=table_name,
            columns=table_info["columns"],
            data=table_info["data"]
        ))
    return tables


def filter_data(table: Table, where_clause: str = "") -> list[dict[str, Any]]:
    """Simple data filtering (mock WHERE clause)."""
    if not where_clause:
        return table.data
    
    # Very simple filtering for demo purposes
    result = []
    for row in table.data:
        # Handle simple patterns like "user_id = 1"
        if "=" in where_clause:
            parts = where_clause.split("=")
            col = parts[0].strip()
            val = parts[1].strip().strip("'\"")
            if col in row:
                try:
                    if str(row[col]) == val:
                        result.append(row)
                except:
                    pass
        else:
            result.append(row)
    return result if result else table.data


# ==============================================================================
# LIFESPAN CONTEXT
# ==============================================================================

@dataclass
class AppContext:
    """Application context containing mock tables."""
    tables: list[Table]


@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    """Manage application lifecycle."""
    # Load mock tables
    tables = get_mock_tables()
    print(f"✓ Loaded {len(tables)} mock tables: {', '.join(t.name for t in tables)}")
    
    try:
        yield AppContext(tables=tables)
    finally:
        print("✓ Shutdown complete")


# ==============================================================================
# MCP SERVER SETUP
# ==============================================================================

mcp = FastMCP(
    name="Demo Database Server",
    instructions="""
I can help you explore a sample database. I have access to:
- Table schemas and data
- Query tools for data analysis
- Analysis prompts and guidance

Available tables: users, products, orders
Try asking: "What tables are available?" or "Analyze the users table"
""",
    lifespan=app_lifespan
)


# ==============================================================================
# RESOURCES: Database Schema
# ==============================================================================

@mcp.resource("db://schema")
def get_database_schema(ctx: Context[ServerSession, AppContext]) -> str:
    """Get complete database schema."""
    app_ctx = ctx.request_context.lifespan_context
    
    schema_doc = "# Database Schema\n\n"
    for table in app_ctx.tables:
        schema_doc += f"## Table: {table.name}\n\n"
        schema_doc += "| Column | Type |\n"
        schema_doc += "|--------|------|\n"
        for col in table.columns:
            schema_doc += f"| {col} | string |\n"
        schema_doc += f"\n**Records**: {len(table.data)}\n\n"
    
    return schema_doc


@mcp.resource("db://table/{table_name}")
def get_table_schema(table_name: str, ctx: Context[ServerSession, AppContext]) -> str:
    """Get schema for a specific table."""
    app_ctx = ctx.request_context.lifespan_context
    
    table = next((t for t in app_ctx.tables if t.name == table_name), None)
    if not table:
        return f"Table '{table_name}' not found."
    
    schema_doc = f"# Table: {table.name}\n\n"
    schema_doc += "## Columns\n\n"
    for col in table.columns:
        schema_doc += f"- **{col}**\n"
    
    schema_doc += f"\n## Sample Data\n\n"
    if table.data:
        schema_doc += "| " + " | ".join(table.columns) + " |\n"
        schema_doc += "| " + " | ".join(["---"] * len(table.columns)) + " |\n"
        for row in table.data[:5]:
            schema_doc += "| " + " | ".join(str(row.get(col, "")) for col in table.columns) + " |\n"
    
    return schema_doc


@mcp.resource("db://tables")
def list_tables(ctx: Context[ServerSession, AppContext]) -> str:
    """List all available tables."""
    app_ctx = ctx.request_context.lifespan_context
    
    tables_doc = "# Available Tables\n\n"
    for table in app_ctx.tables:
        tables_doc += f"- **{table.name}** ({len(table.data)} rows, {len(table.columns)} columns)\n"
    
    return tables_doc


# ==============================================================================
# TOOLS: Query and Analyze
# ==============================================================================

class QueryResult(BaseModel):
    """Result from a query."""
    columns: list[str] = Field(description="Column names")
    rows: list[dict[str, Any]] = Field(description="Data rows")
    row_count: int = Field(description="Number of rows")


@mcp.tool()
async def query_table(
    table_name: str,
    limit: int = Field(default=10, description="Max rows to return")
) -> QueryResult:
    """Query a table and return data."""
    # This is simplified - in real apps you'd parse SQL
    tables = get_mock_tables()
    table = next((t for t in tables if t.name == table_name), None)
    
    if not table:
        raise ValueError(f"Table '{table_name}' not found")
    
    rows = table.data[:limit]
    return QueryResult(
        columns=table.columns,
        rows=rows,
        row_count=len(rows)
    )


@mcp.tool()
async def analyze_table(table_name: str) -> dict[str, Any]:
    """Analyze a table's data."""
    tables = get_mock_tables()
    table = next((t for t in tables if t.name == table_name), None)
    
    if not table:
        raise ValueError(f"Table '{table_name}' not found")
    
    # Calculate basic statistics
    stats = {
        "table_name": table.name,
        "total_rows": len(table.data),
        "columns": table.columns,
        "column_count": len(table.columns),
        "sample_rows": table.data[:3]
    }
    
    # Try to calculate numeric stats
    for col in table.columns:
        try:
            values = [float(row.get(col, 0)) for row in table.data if col in row]
            if values:
                stats[f"{col}_numeric"] = {
                    "min": min(values),
                    "max": max(values),
                    "avg": sum(values) / len(values)
                }
        except (ValueError, TypeError):
            # Not numeric, skip
            pass
    
    return stats


# ==============================================================================
# PROMPTS: Data Analysis Guidance
# ==============================================================================

@mcp.prompt(title="Explore Table")
def prompt_explore(table_name: str) -> str:
    """Guide for exploring a table."""
    return f"""Let's explore the '{table_name}' table.

Please:
1. Describe the table structure
2. Show sample data
3. Explain what this data represents
4. Suggest interesting questions you could ask

Use the query_table tool to load data and analyze_table tool for statistics."""


@mcp.prompt(title="Find Insights")
def prompt_insights(table_name: str) -> str:
    """Guide for finding insights."""
    return f"""Find interesting insights in the '{table_name}' table.

Analyze:
1. What patterns do you see?
2. What's unusual or interesting?
3. What questions could this data answer?
4. How could this be useful?

Use query_table and analyze_table tools to investigate."""


@mcp.prompt(title="Compare Tables")
def prompt_compare(table1: str, table2: str) -> str:
    """Guide for comparing tables."""
    return f"""Compare the '{table1}' and '{table2}' tables.

Analyze:
1. What relationships exist between them?
2. What insights can you get by joining the data?
3. How are they different?
4. How could you use both together?

Use query_table to load and analyze both."""


def main():
    """Run the PostgreSQL MCP Server."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
