#!/usr/bin/env python3
"""
Mail MCP Server entry point for setuptools
"""
import asyncio
from mail_mcp_server import main

def main_sync():
    """Synchronous entry point for setuptools entry point"""
    asyncio.run(main())

if __name__ == "__main__":
    main_sync()
