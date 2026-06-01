# Weather MCP Server

A Model Context Protocol (MCP) server that gives Claude real-time access to US weather data via the [National Weather Service API](https://www.weather.gov/documentation/services-web-api).

## What it does

Exposes two tools Claude can call during a conversation:

| Tool | Description |
|---|---|
| `get_alerts` | Get active weather alerts for any US state |
| `get_forecast` | Get a 5-period weather forecast for a lat/lon location |

**Example prompts once connected:**
- "Are there any weather alerts in Florida right now?"
- "What's the forecast for New York City?" *(lat: 40.7128, lon: -74.0060)*

## Setup

**Requirements:** Python 3.10+, [uv](https://docs.astral.sh/uv/)

```bash
git clone https://github.com/shravyaamarnath/weather-mcp-server
cd weather-mcp-server
uv venv
uv add "mcp[cli]" httpx
```

## Connect to Claude Desktop

Add this to your `claude_desktop_config.json`:

**macOS/Linux:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "weather": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/weather-mcp-server",
        "run",
        "weather.py"
      ]
    }
  }
}
```

Restart Claude Desktop — you'll see the tools appear in the hammer icon menu.

## How it works

Built with [FastMCP](https://github.com/modelcontextprotocol/python-sdk), the Python MCP SDK. Each tool is a decorated async function — FastMCP handles the protocol, JSON-RPC transport, and schema generation automatically.

```python
@mcp.tool()
async def get_alerts(state: str) -> str:
    """Get active weather alerts for a US state.

    Args:
        state: Two-letter US state code (e.g. CA, NY)
    """
    ...
```

Claude reads the docstring to decide when to use the tool, and the type hints to know what arguments to pass.

## MCP concepts

MCP servers expose three types of capabilities to LLMs:
- **Tools** — functions the LLM can call (this project)
- **Resources** — read-only data the LLM can access
- **Prompts** — reusable prompt templates

Learn more: [modelcontextprotocol.io](https://modelcontextprotocol.io)
