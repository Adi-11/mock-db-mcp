# Quick Start Guide - PostgreSQL MCP Server

## 5-Minute Setup

### Step 1: Install Dependencies
```bash
cd /path/to/my-first-mcp-server
uv sync
```

### Step 2: Set Database Connection
```bash
export DATABASE_URL="postgresql://user:password@localhost:5432/your_database"
```

### Step 3: Run the Server
```bash
uv run mcp dev main.py
```

### Step 4: Test with MCP Inspector (in another terminal)
```bash
npx -y @modelcontextprotocol/inspector
```

Then open your browser and connect to `http://localhost:8000/mcp`

---

## What You Get

| Component | Description | Example |
|-----------|-------------|---------|
| **Resources** | Static database schema information | `db://schema`, `db://tables`, `db://table/users` |
| **Tools** | Execute queries and analyze data | `execute_sql_query`, `analyze_table` |
| **Prompts** | Pre-filled analysis templates | `Exploratory Data Analysis`, `Data Quality Assessment` |

---

## Example Interactions

### View All Tables
In the MCP Inspector, read resource: `db://tables`

### Get Table Schema
Read resource: `db://table/orders`

### Run a Query
Call tool `execute_sql_query` with:
```json
{
  "query": "SELECT * FROM customers WHERE country = 'USA'"
}
```

### Analyze Data
Call tool `analyze_table` with:
```json
{
  "table_name": "products"
}
```

---

## With Claude Desktop

### Install the Server
```bash
uv run mcp install main.py --name "PostgreSQL Analysis"
```

### Use in Claude
Ask Claude:
- "What tables do I have?"
- "Analyze the sales table"
- "Run this query: SELECT COUNT(*) FROM orders"
- "Give me a data quality assessment of the users table"

---

## Security Summary

✅ Only SELECT queries allowed
✅ Dangerous keywords blocked (DROP, DELETE, etc.)
✅ Results automatically limited
✅ Read-only access to database
✅ Safe for production use with proper network policies

---

## Troubleshooting

**Can't connect to database?**
```bash
# Test your connection string
psql postgresql://user:password@host:5432/db_name
```

**Server won't start?**
```bash
# Check Python syntax
uv run python -m py_compile main.py

# Check dependencies
uv pip list | grep -E "psycopg|mcp|pydantic"
```

**Queries timing out?**
- Results are limited to 100 rows by default
- Use the MCP Inspector to adjust the `limit` parameter
- Complex queries may timeout - simplify if needed

---

## Next Steps

1. **Add custom tools** - Modify `main.py` to add domain-specific analysis
2. **Add more prompts** - Create industry-specific analysis templates
3. **Deploy to production** - Use the streamable HTTP transport for deployment
4. **Add authentication** - Implement OAuth for multi-user access

See [README.md](README.md) for full documentation.
