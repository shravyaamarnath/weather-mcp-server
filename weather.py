import sys
import logging
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

# Configure logging to stderr — NEVER print to stdout in a stdio-based MCP server
# because stdout is the JSON-RPC channel to the client.
logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger(__name__)

# FastMCP is the high-level Python SDK class.
# The string "weather" becomes the server's display name.
mcp = FastMCP("weather")

NWS_API_BASE = "https://api.weather.gov"
USER_AGENT = "weather-app/1.0"


# ── Helper functions ──────────────────────────────────────────────────────────

async def make_nws_request(url: str) -> dict[str, Any] | None:
    """Call the National Weather Service API and return parsed JSON, or None on error."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("NWS request failed: %s", e)
            return None


def format_alert(feature: dict) -> str:
    props = feature["properties"]
    return (
        f"Event: {props.get('event', 'Unknown')}\n"
        f"Area: {props.get('areaDesc', 'Unknown')}\n"
        f"Severity: {props.get('severity', 'Unknown')}\n"
        f"Description: {props.get('description', 'No description available')}\n"
        f"Instructions: {props.get('instruction', 'No specific instructions provided')}"
    )


# ── Tools ─────────────────────────────────────────────────────────────────────
# The @mcp.tool() decorator registers the function as an MCP tool.
# FastMCP automatically generates the JSON Schema for Claude from:
#   - the type hints on parameters
#   - the docstring (becomes the tool description + per-arg descriptions)

@mcp.tool()
async def get_alerts(state: str) -> str:
    """Get active weather alerts for a US state.

    Args:
        state: Two-letter US state code (e.g. CA, NY)
    """
    url = f"{NWS_API_BASE}/alerts/active/area/{state}"
    data = await make_nws_request(url)

    if not data or "features" not in data:
        return "Unable to fetch alerts or no alerts found."
    if not data["features"]:
        return "No active alerts for this state."

    alerts = [format_alert(feature) for feature in data["features"]]
    return "\n---\n".join(alerts)


@mcp.tool()
async def get_forecast(latitude: float, longitude: float) -> str:
    """Get weather forecast for a location.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
    """
    points_url = f"{NWS_API_BASE}/points/{latitude},{longitude}"
    points_data = await make_nws_request(points_url)

    if not points_data:
        return "Unable to fetch forecast data for this location."

    forecast_url = points_data["properties"]["forecast"]
    forecast_data = await make_nws_request(forecast_url)

    if not forecast_data:
        return "Unable to fetch detailed forecast."

    periods = forecast_data["properties"]["periods"]
    forecasts = []
    for period in periods[:5]:  # Next 5 time periods
        forecasts.append(
            f"{period['name']}:\n"
            f"  Temperature: {period['temperature']}°{period['temperatureUnit']}\n"
            f"  Wind: {period['windSpeed']} {period['windDirection']}\n"
            f"  Forecast: {period['detailedForecast']}"
        )
    return "\n---\n".join(forecasts)


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    # transport="stdio" means the server reads/writes JSON-RPC over stdin/stdout.
    # This is what Claude Desktop (and Claude Code) use to spawn and talk to servers.
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
