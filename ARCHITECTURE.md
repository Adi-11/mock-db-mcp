# Architecture and Design

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        LLM Client Layer                          │
│                    (Claude, Other LLMs)                          │
│                        (via MCP Protocol)                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ MCP Messages (JSON-RPC)
                         │
┌────────────────────────▼────────────────────────────────────────┐
│              FastMCP Server (main.py)                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Resource Handlers (3 resources)                          │   │
│  │  - db://schema        - Complete database schema         │   │
│  │  - db://tables        - List of tables                   │   │
│  │  - db://table/{name}  - Individual table schema          │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Tool Handlers (3 tools)                                  │   │
│  │  - execute_sql_query  - Run SELECT queries               │   │
│  │  - table_summary      - Get row count + samples          │   │
│  │  - analyze_table      - Statistical analysis             │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Prompt Templates (5 prompts)                             │   │
│  │  - Exploratory Data Analysis                             │   │
│  │  - Data Quality Assessment                               │   │
│  │  - Statistical Analysis                                  │   │
│  │  - Business Insights                                     │   │
│  │  - Data Dictionary Generation                            │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Lifespan Management                                      │   │
│  │  - Database Connection (on startup)                      │   │
│  │  - Schema Caching (on startup)                           │   │
│  │  - Connection Cleanup (on shutdown)                      │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Request Processing                                       │   │
│  │  - Message parsing and routing                           │   │
│  │  - Tool parameter validation                             │   │
│  │  - Response serialization                                │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ async queries
                         │
┌────────────────────────▼────────────────────────────────────────┐
│           Psycopg3 (PostgreSQL Async Driver)                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Query Execution Engine                                   │   │
│  │  - parameterized queries                                 │   │
│  │  - result fetching                                       │   │
│  │  - error handling                                        │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Connection Management                                    │   │
│  │  - async connection pooling                              │   │
│  │  - cursor management                                     │   │
│  │  - transaction handling                                  │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ TCP/IP (typically port 5432)
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                  PostgreSQL Database                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Schema Information (information_schema)                  │   │
│  │  - tables                                                │   │
│  │  - columns                                               │   │
│  │  - constraints                                           │   │
│  │  - relationships                                         │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ User Tables (data)                                       │   │
│  │  - all user-created tables                               │   │
│  │  - accessible via SELECT queries only                    │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Resource Read Flow
```
Client: "Get resource db://schema"
    ↓
FastMCP: Route to get_database_schema()
    ↓
Handler: Get cached tables from app context
    ↓
Format: Build markdown document
    ↓
Return: Complete schema document
```

### 2. Tool Call Flow
```
Client: "Call execute_sql_query with {query: 'SELECT ...'}"
    ↓
FastMCP: Parse request, validate parameters
    ↓
Validation: Check if query is SELECT only
    ↓
Execution: execute_query() with safety checks
    ↓
Database: Execute parameterized query
    ↓
Processing: Fetch results, build response
    ↓
Return: QueryResult with columns, rows, row_count
```

### 3. Prompt Retrieval Flow
```
Client: "Get prompt 'Exploratory Data Analysis' with {table_name: 'users'}"
    ↓
FastMCP: Route to prompt_eda()
    ↓
Template: Fill in parameters
    ↓
Return: Complete prompt text for LLM
```

## Component Interactions

### FastMCP Server
- **Responsibility**: Protocol handling, routing, request/response management
- **Imports**: `from mcp.server.fastmcp import FastMCP, Context`
- **Key Methods**: `run()`, decorators (`@tool`, `@resource`, `@prompt`)

### Database Module
- **Responsibility**: PostgreSQL connectivity, schema discovery, query execution
- **Key Functions**:
  - `get_database_connection()` - Establish async connection
  - `get_tables()` - Discover all tables
  - `execute_query()` - Safe query execution
  - `get_table_columns()` - Extract column metadata

### Lifespan Management
- **Responsibility**: Application lifecycle, resource initialization
- **Timing**:
  - On Startup: Load schema once
  - Per Request: Access cached schema
  - On Shutdown: Clean up connections
- **Context**: `AppContext` holds connection + tables

### Request Context
```python
@dataclass
class AppContext:
    connection: psycopg.AsyncConnection    # Active DB connection
    tables: list[Table]                    # Cached table metadata

# In handlers:
app_ctx = ctx.request_context.lifespan_context
```

## Safety & Security Design

### Query Validation Layer
```python
def execute_query(conn, query, limit=100):
    # 1. Check it's a SELECT
    if not query.strip().upper().startswith("SELECT"):
        raise ValueError("Only SELECT allowed")
    
    # 2. Block dangerous keywords
    dangerous = ["DROP", "DELETE", "UPDATE", "INSERT", ...]
    for keyword in dangerous:
        if keyword in query.upper():
            raise ValueError(f"Forbidden keyword: {keyword}")
    
    # 3. Add LIMIT if missing
    if "LIMIT" not in query.upper():
        query = f"{query}\nLIMIT {limit}"
    
    # 4. Execute safely
    return cursor.execute(query)
```

### Defense in Depth
```
┌─ INPUT VALIDATION
│  ├─ Check query type (SELECT only)
│  ├─ Block dangerous keywords
│  └─ Validate parameters
│
├─ EXECUTION SAFETY
│  ├─ Async connection (no blocking)
│  ├─ Automatic limiting
│  ├─ Exception handling
│  └─ Timeout protection
│
└─ OUTPUT SAFETY
   ├─ Format results safely
   ├─ No sensitive metadata
   └─ Consistent error messages
```

## Caching Strategy

### What's Cached 🟢
- **Database metadata** (tables, columns, schemas)
- **Loaded once at startup** via lifespan
- **Zero latency** for resource reads

### What's Not Cached 🟡
- **Query results** (always fresh)
- **Table data** (use execute_sql_query for latest)
- **Statistics** (computed on demand via analyze_table)

### Cache Invalidation
- Manual: Restart server to reload schema
- Future: Add `send_resource_list_changed()` to detect changes

## Async Design

### Non-blocking Operations
```
All I/O is async:
├─ Database connections
├─ Query execution
├─ Schema discovery
└─ Result fetching

Benefits:
├─ Handles multiple concurrent LLM requests
├─ Prevents blocking
├─ Scales better than sync code
└─ Works well with FastMCP's async design
```

### Key Pattern
```python
# All database functions are async
async def execute_query(conn, query, limit=100):
    async with conn.cursor() as cur:
        await cur.execute(query)
        rows = await cur.fetchall()
    return rows

# Tools use async
@mcp.tool()
async def my_tool(param: str, ctx: Context) -> dict:
    result = await execute_query(...)
    return result
```

## Error Handling

### Error Categories

1. **Validation Errors** (before execution)
   ```
   Query validation fails
     ↓
   ValueError with clear message
     ↓
   Return to client
   ```

2. **Connection Errors** (during startup)
   ```
   psycopg.Error on connect
     ↓
   Print error and exit
     ↓
   Client sees connection failure
   ```

3. **Execution Errors** (during query)
   ```
   psycopg.Error during query
     ↓
   Catch and wrap
     ↓
   Return error message to client
   ```

4. **Data Errors** (during analysis)
   ```
   Type mismatch / data issue
     ↓
   Graceful fallback
     ↓
   Return partial results + explanation
   ```

## Extensibility Points

### Adding Custom Tools
```python
@mcp.tool()
async def my_tool(param: str, ctx: Context) -> ReturnType:
    """Tool docstring."""
    app_ctx = ctx.request_context.lifespan_context
    # Access: app_ctx.connection, app_ctx.tables
    pass
```

### Adding Custom Resources
```python
@mcp.resource("scheme://path/{param}")
def my_resource(param: str, ctx: Context) -> str:
    """Resource docstring."""
    app_ctx = ctx.request_context.lifespan_context
    return resource_content
```

### Adding Custom Prompts
```python
@mcp.prompt(title="My Prompt")
def my_prompt(param: str) -> str:
    """Prompt docstring."""
    return f"Use parameter: {param}"
```

### Custom Lifespan
```python
@asynccontextmanager
async def custom_lifespan(server: FastMCP) -> AsyncIterator[CustomContext]:
    # Startup
    resources = await initialize()
    try:
        yield CustomContext(resources=resources)
    finally:
        # Shutdown
        await resources.cleanup()

mcp = FastMCP(name="Server", lifespan=custom_lifespan)
```

## Performance Considerations

### Startup
- **Latency**: 100-500ms (database connection + schema load)
- **Why**: Full schema introspection of all tables
- **Optimization**: Cache schema between restarts

### Resource Reads
- **Latency**: <1ms (in-memory cached data)
- **Why**: Schemas loaded at startup
- **Scalability**: O(1) - constant time access

### Tool Execution
- **Latency**: 10-500ms (depends on query)
- **Why**: Database query execution time varies
- **Limiting**: Results capped at 100 rows (configurable)

### Concurrent Requests
- **Capacity**: Multiple concurrent LLM requests
- **Limit**: Single async connection (pool in production)
- **Queueing**: Requests queue naturally via async event loop

## Deployment Scenarios

### Development
```
FastMCP Server (stdio)
    ↓
Claude Inspector or MCP test tool
    ↓
PostgreSQL on localhost
```

### Claude Desktop
```
FastMCP Server (stdio)
    ↓
Claude Desktop (reads stdin/stdout)
    ↓
PostgreSQL (any network location)
```

### Production HTTP
```
FastMCP Server (streamable-http)
    ↓
Load Balancer
    ↓
Multiple Server Instances (stateless)
    ↓
PostgreSQL (with connection pooling)
```

### Docker/Kubernetes
```
FastMCP Server (in container)
    ↓
Docker / Kubernetes orchestration
    ↓
PostgreSQL (managed or external)
```

---

**Design Principles**:
- ✅ Simplicity first
- ✅ Safety by default
- ✅ Async throughout
- ✅ Extensible architecture
- ✅ Clear error handling
- ✅ Production-ready
