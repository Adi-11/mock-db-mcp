# Simple MCP Demo Server

A beginner-friendly Model Context Protocol (MCP) server with **mock data** - no database setup needed!

## Features ✨

- 📚 **3 Resources**: Browse database schema with built-in sample data
- 🔍 **2 Tools**: Query tables and analyze data
- 💡 **3 Prompts**: Get guided analysis suggestions
- 🚀 **Zero Setup**: Runs immediately, no PostgreSQL needed
- 📖 **Beginner-Friendly**: Clean, simple, well-commented code

## Quick Start (60 seconds)

### 1. Install
```bash
cd /home/jacob/Desktop/MCP/my-first-mcp-server
uv sync
```

### 2. Run
```bash
uv run main.py
```

### 3. Use with Claude
```bash
uv run mcp install main.py
```

Then open Claude Desktop and ask:
- "What tables are available?"
- "Analyze the users table"
- "Query the orders table"

## No Configuration Needed

The mock database includes:
- **users** - 4 users with name, email, age
- **products** - 4 products with price, stock  
- **orders** - 5 orders relating users to products

Everything runs in memory. No database connection needed!

## What You Can Do

### Resources
- `db://schema` - See all table schemas
- `db://tables` - List available tables
- `db://table/{name}` - Details on a specific table

### Tools
- `query_table` - Get data from a table
- `analyze_table` - Get statistics and insights

### Prompts
- **Explore Table** - Learn about a table's data
- **Find Insights** - Discover patterns and trends
- **Compare Tables** - See how tables relate

## Perfect For

✅ Learning MCP basics
✅ Understanding how tools, resources, prompts work
✅ Testing MCP with Claude
✅ Starting a new MCP project

## Code Structure

The implementation is small and simple:

- **Mock Database** (lines 1-100): In-memory data tables
- **MCP Server** (lines 100-180): FastMCP setup
- **Resources** (lines 180-220): Browse schemas
- **Tools** (lines 220-270): Query and analyze
- **Prompts** (lines 270-300): Analysis guidance

Total: ~280 lines of well-commented Python code

## Extending It

### Add Your Own Data

Edit `MOCK_TABLES` in [main.py](main.py):

```python
MOCK_TABLES = {
    "customers": {
        "columns": ["id", "name", "email"],
        "data": [
            {"id": 1, "name": "John", "email": "john@example.com"},
        ]
    }
}
```

### Add a New Tool

```python
@mcp.tool()
async def my_tool(param: str) -> str:
    """Do something useful."""
    return f"Result for {param}"
```

### Add a New Prompt

```python
@mcp.prompt(title="My Prompt")
def my_prompt(param: str) -> str:
    """Guide for analysis."""
    return f"Analyze {param} by..."
```

## Learn More

- [MCP Protocol](https://modelcontextprotocol.io/)
- [Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [FastMCP Docs](https://modelcontextprotocol.github.io/python-sdk/)

## Next Level

Ready for a real database? Switch to the original version with PostgreSQL support by adding:

```python
import psycopg
# Connect to real PostgreSQL database
```

See [original branch] for full PostgreSQL integration.

#### For Development/Testing (with MCP Inspector)
```bash
uv run mcp dev main.py
```

Then in another terminal, run the MCP Inspector:
```bash
npx -y @modelcontextprotocol/inspector
```

#### For Claude Desktop
```bash
uv run mcp install main.py --name "Demo Database"
```

## Example Interactions

### With Claude
1. Install in Claude Desktop
2. Ask questions like:
   - "What tables are available?"
   - "Show me the users table schema"
   - "Analyze the orders table"
   - "Use the Explore Table prompt for products"

### Direct Testing
```bash
# Start the server
uv run mcp dev main.py

# In another terminal, use MCP Inspector
npx -y @modelcontextprotocol/inspector
# Then connect to http://localhost:8000/mcp
```

## Minimal Code

The full implementation is just **~280 lines**:

1. **Mock data** - 3 simple tables with sample data
2. **Resources** - Browse schemas  
3. **Tools** - Query and analyze
4. **Prompts** - Analysis guidance

Perfect for learning how MCP works!

## Requirements

- Python 3.10+
- Dependencies (just 2!):
  - `mcp[cli]>=1.26.0`
  - `pydantic>=2.0.0`

That's it! No PostgreSQL, no external databases, no configuration.

## Troubleshooting

**"Port already in use"?**
```bash
# Change the default port in main.py or use the inspector
```

**Want to see what tools/resources are available?**
```bash
# Use the MCP Inspector UI to explore everything
```

**Want to modify the mock data?**
```bash
# Edit MOCK_TABLES in main.py to add your own tables
```

## Next Steps

1. ✅ Run the server
2. ✅ Test with MCP Inspector
3. ✅ Try with Claude
4. ✅ Add your own mock tables
5. ✅ Create custom tools
6. ✅ Connect a real database when ready

## Resources

- [MCP Specification](https://modelcontextprotocol.io/)
- [Python SDK on GitHub](https://github.com/modelcontextprotocol/python-sdk)
- [FastMCP Documentation](https://modelcontextprotocol.github.io/python-sdk/)

## License

MIT
