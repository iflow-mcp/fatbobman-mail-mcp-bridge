#!/usr/bin/env python3
"""
Mail MCP Server - Enable AI to access macOS Mail emails

Provides six tools:
1. get_email_path - Get file path of a single email
2. get_thread_paths - Get all file paths in an email thread
3. read_email - Parse and read plain text content of a single email (includes attachment metadata)
4. read_thread - Parse and read all emails in an entire thread
5. extract_attachments - Extract specific attachments from an email
6. cleanup_attachments - Clean up temporary attachment directories

Run with:
    python3 mail_mcp_server.py
"""

import sys
import json
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from get_email_path import get_email_path as get_single_email_path
from get_thread_paths import get_thread_paths as get_all_thread_paths
from parse_email import parse_email_file
from extract_attachments import extract_attachments
from cleanup_attachments import cleanup_attachments

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Error: mcp library not installed", file=sys.stderr)
    print("Please run: pip install mcp", file=sys.stderr)
    sys.exit(1)


# Create MCP server
app = Server("mail-server")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available tools"""
    return [
        Tool(
            name="get_email_path",
            description="Get the absolute path to an email file by RFC Message-ID. Returns the full file system path.",
            inputSchema={
                "type": "object",
                "properties": {
                    "message_id": {
                        "type": "string",
                        "description": "RFC Message-ID (e.g., '<abc@example.com>'). Angle brackets are optional."
                    }
                },
                "required": ["message_id"]
            }
        ),
        Tool(
            name="get_thread_paths",
            description="Get all email file paths in a conversation thread. Provide any Message-ID from the thread to retrieve all related emails.",
            inputSchema={
                "type": "object",
                "properties": {
                    "message_id": {
                        "type": "string",
                        "description": "Any Message-ID from the thread (angle brackets optional)"
                    }
                },
                "required": ["message_id"]
            }
        ),
        Tool(
            name="read_email",
            description="Parse and read the plain text content of a single email. Returns sender, recipients, subject, body, and attachment metadata. Optimized for AI analysis.",
            inputSchema={
                "type": "object",
                "properties": {
                    "message_id": {
                        "type": "string",
                        "description": "RFC Message-ID (angle brackets optional)"
                    }
                },
                "required": ["message_id"]
            }
        ),
        Tool(
            name="read_thread",
            description="Read all emails in an entire conversation thread. Returns a chronological list with sender, subject, body, and attachments. Automatically trims quoted text for efficiency.",
            inputSchema={
                "type": "object",
                "properties": {
                    "message_id": {
                        "type": "string",
                        "description": "Any Message-ID from the thread"
                    }
                },
                "required": ["message_id"]
            }
        ),
        Tool(
            name="extract_attachments",
            description="Extract specific attachments from an email by file path. Returns the extracted file paths in /tmp/mail-mcp-attachments/",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_file_path": {
                        "type": "string",
                        "description": "Full path to the .emlx email file"
                    }
                },
                "required": ["email_file_path"]
            }
        ),
        Tool(
            name="cleanup_attachments",
            description="Clean up temporary attachment directories created by extract_attachments. Removes extracted files to free disk space.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls"""
    try:
        if name == "get_email_path":
            result = get_single_email_path(arguments.get("message_id"))
        elif name == "get_thread_paths":
            result = get_all_thread_paths(arguments.get("message_id"))
        elif name == "read_email":
            result = parse_email_file(arguments.get("message_id"))
        elif name == "read_thread":
            result = get_all_thread_paths(arguments.get("message_id"))
            if result.get("success"):
                emails = []
                for path in result.get("file_paths", []):
                    try:
                        email_data = parse_email_file(path)
                        if email_data.get("success"):
                            emails.append(email_data)
                    except Exception:
                        pass
                result = {
                    "success": True,
                    "thread": emails,
                    "count": len(emails)
                }
        elif name == "extract_attachments":
            result = extract_attachments(arguments.get("email_file_path"))
        elif name == "cleanup_attachments":
            result = cleanup_attachments()
        else:
            result = {"success": False, "error": f"Unknown tool: {name}"}

        return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

    except Exception as e:
        error_result = {
            "success": False,
            "error": str(e),
            "tool": name,
            "arguments": arguments
        }
        return [TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]


async def main():
    """Main entry point"""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


def main_sync():
    """Synchronous entry point for setuptools entry point"""
    import asyncio
    asyncio.run(main())


if __name__ == "__main__":
    main_sync()