#!/usr/bin/env python3

import asyncio
import json
import os
import sys
from typing import Any, Dict, List, Optional, Union

import httpx
from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Load environment variables
load_dotenv()

# Create MCP server
server = Server("unsplash-mcp-server")

@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="search_photos",
            description="Search for Unsplash photos",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search keyword"
                    },
                    "page": {
                        "type": "integer",
                        "description": "Page number (1-based)",
                        "default": 1
                    },
                    "per_page": {
                        "type": "integer",
                        "description": "Results per page (1-30)",
                        "default": 10
                    },
                    "order_by": {
                        "type": "string",
                        "description": "Sort method (relevant or latest)",
                        "default": "relevant"
                    },
                    "color": {
                        "type": "string",
                        "description": "Color filter (black_and_white, black, white, yellow, orange, red, purple, magenta, green, teal, blue)",
                        "optional": True
                    },
                    "orientation": {
                        "type": "string",
                        "description": "Orientation filter (landscape, portrait, squarish)",
                        "optional": True
                    }
                },
                "required": ["query"]
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls."""
    if name == "search_photos":
        return await search_photos(**arguments)
    else:
        raise ValueError(f"Unknown tool: {name}")

async def search_photos(
    query: str,
    page: int = 1,
    per_page: int = 10,
    order_by: str = "relevant",
    color: Optional[str] = None,
    orientation: Optional[str] = None
) -> List[TextContent]:
    """Search for Unsplash photos."""
    access_key = os.getenv("UNSPLASH_ACCESS_KEY")
    if not access_key:
        return [TextContent(
            type="text",
            text="Error: Missing UNSPLASH_ACCESS_KEY environment variable"
        )]

    params = {
        "query": query,
        "page": page,
        "per_page": min(per_page, 30),
        "order_by": order_by,
    }

    if color:
        params["color"] = color
    if orientation:
        params["orientation"] = orientation

    headers = {
        "Accept-Version": "v1",
        "Authorization": f"Client-ID {access_key}"
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.unsplash.com/search/photos",
                params=params,
                headers=headers
            )
            response.raise_for_status()
            data = response.json()

            results = []
            for photo in data["results"]:
                photo_info = {
                    "id": photo["id"],
                    "description": photo.get("description"),
                    "urls": photo["urls"],
                    "width": photo["width"],
                    "height": photo["height"]
                }
                results.append(photo_info)

            return [TextContent(
                type="text",
                text=json.dumps(results, indent=2)
            )]

    except httpx.HTTPStatusError as e:
        return [TextContent(
            type="text",
            text=f"HTTP error: {e.response.status_code} - {e.response.text}"
        )]
    except Exception as e:
        return [TextContent(
            type="text",
            text=f"Request error: {str(e)}"
        )]

async def main():
    """Main entry point."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())