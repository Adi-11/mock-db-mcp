# Extension Examples

This file shows how to add custom functionality to the PostgreSQL MCP server.

## Adding Custom Tools

### Example 1: Table Row Count Tool

```python
@mcp.tool()
async def get_row_counts(
    ctx: Context[ServerSession, AppContext] = None
) -> dict[str, int]:
    """Get row counts for all tables in the database."""
    app_ctx = ctx.request_context.lifespan_context
    
    row_counts = {}
    for table in app_ctx.tables:
        try:
            result = await execute_query(
                app_ctx.connection,
                f"SELECT COUNT(*) as count FROM {table.schema}.{table.name}",
                limit=1
            )
            if result["rows"]:
                row_counts[f"{table.schema}.{table.name}"] = result["rows"][0]["count"]
        except ValueError:
            row_counts[f"{table.schema}.{table.name}"] = "Error"
    
    return row_counts
```

### Example 2: Find Missing Values Tool

```python
@mcp.tool()
async def find_nulls(
    table_name: str,
    ctx: Context[ServerSession, AppContext] = None
) -> dict[str, dict[str, Any]]:
    """Find NULL values in each column of a table."""
    app_ctx = ctx.request_context.lifespan_context
    
    # Get table columns
    table = next((t for t in app_ctx.tables if t.name == table_name), None)
    if not table:
        raise ValueError(f"Table '{table_name}' not found")
    
    null_counts = {}
    for col in table.columns:
        result = await execute_query(
            app_ctx.connection,
            f"""
            SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN {col.name} IS NULL THEN 1 END) as null_count
            FROM {table_name}
            """
        )
        if result["rows"]:
            row = result["rows"][0]
            null_pct = (row["null_count"] / row["total"] * 100) if row["total"] > 0 else 0
            null_counts[col.name] = {
                "total_rows": row["total"],
                "null_count": row["null_count"],
                "null_percentage": round(null_pct, 2)
            }
    
    return null_counts
```

### Example 3: Find Duplicates Tool

```python
@mcp.tool()
async def find_duplicates(
    table_name: str,
    column_name: str,
    ctx: Context[ServerSession, AppContext] = None
) -> dict[str, Any]:
    """Find duplicate values in a specific column."""
    app_ctx = ctx.request_context.lifespan_context
    
    result = await execute_query(
        app_ctx.connection,
        f"""
        SELECT {column_name}, COUNT(*) as occurrences
        FROM {table_name}
        GROUP BY {column_name}
        HAVING COUNT(*) > 1
        ORDER BY occurrences DESC
        LIMIT 100
        """
    )
    
    return {
        "duplicate_values": result["rows"],
        "total_duplicated_rows": sum(r["occurrences"] - 1 for r in result["rows"])
    }
```

## Adding Custom Prompts

### Example: Data Governance Prompt

```python
@mcp.prompt(title="Data Governance Review")
def prompt_data_governance(table_name: str) -> str:
    """Prompt for reviewing data governance of a table."""
    return f"""Assess the data governance and compliance status of the '{table_name}' table.

Please evaluate:
1. **Access Control**: Who should have access to this table?
2. **Retention**: How long should this data be retained?
3. **Sensitivity**: What is the sensitivity level of the data?
4. **Compliance**: What regulations apply (GDPR, CCPA, etc.)?
5. **Audit Trail**: Is there adequate logging/audit capability?
6. **Data Quality**: Are there quality standards this data should meet?
7. **Documentation**: Is the data adequately documented?

Use the available tools to:
- Review the table structure and data types
- Analyze the data content
- Check for sensitive information (emails, phones, IDs)
- Assess data quality issues"""
```

### Example: Performance Analysis Prompt

```python
@mcp.prompt(title="Database Performance Analysis")
def prompt_performance() -> str:
    """Prompt for analyzing database performance."""
    return """Analyze the performance characteristics of this database.

Focus on:
1. **Query Patterns**: What types of queries are most common?
2. **Slow Tables**: Which tables are largest and may have performance issues?
3. **Indexing**: What columns should be indexed based on the schema?
4. **Normalization**: Is the schema well-normalized?
5. **Bottlenecks**: Where are potential performance bottlenecks?
6. **Optimization**: What optimizations would help?
7. **Partitioning**: Would table partitioning help?

Use tools to:
- Get table sizes and row counts
- Analyze column data types and constraints
- Review relationships between tables"""
```

## Advanced: Connection Pool Management

To add connection pooling for production use:

```python
from asyncpg import create_pool

@dataclass
class AppContext:
    """Application context with connection pool."""
    pool: AsyncConnectionPool
    tables: list[Table]

@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    """Manage application lifecycle with connection pooling."""
    connection_string = os.environ.get("DATABASE_URL")
    
    # Create connection pool
    pool = await create_pool(
        connection_string,
        min_size=5,
        max_size=20,
        command_timeout=60
    )
    
    try:
        # Get tables using a connection from the pool
        async with pool.acquire() as conn:
            tables = await get_tables(conn)
        
        yield AppContext(pool=pool, tables=tables)
    finally:
        await pool.close()
```

## Custom Resource with Dynamic Data

```python
@mcp.resource("db://stats/tables")
async def get_all_table_stats(ctx: Context[ServerSession, AppContext]) -> str:
    """Get statistics for all tables dynamically."""
    app_ctx = ctx.request_context.lifespan_context
    
    stats = "# Table Statistics\n\n"
    for table in app_ctx.tables:
        try:
            result = await execute_query(
                app_ctx.connection,
                f"SELECT COUNT(*) as cnt FROM {table.schema}.{table.name}"
            )
            count = result["rows"][0]["cnt"] if result["rows"] else 0
            stats += f"- {table.schema}.{table.name}: {count} rows\n"
        except:
            stats += f"- {table.schema}.{table.name}: Error reading\n"
    
    return stats
```

## Custom Tool with Structured Input

```python
from typing import TypedDict

class DateRangeQuery(TypedDict):
    """Parameters for a date range query."""
    table_name: str
    date_column: str
    start_date: str
    end_date: str

@mcp.tool()
async def query_by_date_range(
    params: DateRangeQuery,
    ctx: Context[ServerSession, AppContext] = None
) -> QueryResult:
    """Query a table for records within a date range."""
    query = f"""
    SELECT * 
    FROM {params['table_name']}
    WHERE {params['date_column']} >= '{params['start_date']}'
      AND {params['date_column']} <= '{params['end_date']}'
    LIMIT 1000
    """
    
    app_ctx = ctx.request_context.lifespan_context
    result = await execute_query(app_ctx.connection, query)
    
    return QueryResult(
        columns=result["columns"],
        rows=result["rows"],
        row_count=result["row_count"]
    )
```

## Adding Error Handling

```python
@mcp.tool()
async def safe_analyze_table(
    table_name: str,
    ctx: Context[ServerSession, AppContext] = None
) -> dict[str, Any]:
    """Safely analyze a table with comprehensive error handling."""
    app_ctx = ctx.request_context.lifespan_context
    
    try:
        # Validate table exists
        if not any(t.name == table_name for t in app_ctx.tables):
            return {
                "error": "Table not found",
                "table_name": table_name,
                "status": "failed"
            }
        
        # Attempt analysis
        result = await execute_query(
            app_ctx.connection,
            f"SELECT COUNT(*) as total FROM {table_name}"
        )
        
        return {
            "table_name": table_name,
            "status": "success",
            "row_count": result["rows"][0]["total"] if result["rows"] else 0
        }
        
    except asyncio.TimeoutError:
        return {
            "error": "Query timeout",
            "table_name": table_name,
            "status": "timeout"
        }
    except psycopg.Error as e:
        return {
            "error": str(e),
            "table_name": table_name,
            "status": "db_error"
        }
    except Exception as e:
        return {
            "error": str(e),
            "table_name": table_name,
            "status": "unknown_error"
        }
```

## Testing Custom Tools

```bash
# Run the server in development mode
uv run mcp dev main.py

# In another terminal, test your new tool using the inspector
# Or use curl to test directly
curl -X POST http://localhost:8000/mcp/tools/your_tool_name \
  -H "Content-Type: application/json" \
  -d '{"param1": "value1"}'
```

## Deployment Considerations

When deploying to production, consider:

1. **Connection Pooling** - Use asyncpg pools instead of single connections
2. **Timeouts** - Set reasonable query timeouts
3. **Logging** - Add comprehensive logging for debugging
4. **Rate Limiting** - Implement rate limits to prevent abuse
5. **Authentication** - Add OAuth or API key authentication
6. **Monitoring** - Monitor connection health and query performance
7. **Caching** - Cache schema information that doesn't change often

See README.md for production deployment options.
