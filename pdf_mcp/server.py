"""Nutrient PDF MCP Server - Advanced PDF object tree investigation with lazy loading support."""

import asyncio
import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

import mcp.server.stdio
import mcp.types as types
from mcp.server import Server
from mcp.server.models import InitializationOptions, ServerCapabilities

from .exceptions import PDFMCPError
from .parser import PDFObjectTreeParser

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFMCPServer:
    """Nutrient PDF MCP Server - Advanced PDF object tree investigation.

    Provides tools for:
    - Lazy loading of PDF object trees
    - Selective resolution of indirect objects
    - Path-based navigation through PDF structure
    """

    def __init__(self, name: str = "nutrient-pdf-mcp") -> None:
        self.server: Server = Server(name)
        self.parser = PDFObjectTreeParser()
        self._setup_handlers()

    def _setup_handlers(self) -> None:
        """Set up MCP server handlers."""

        @self.server.list_tools()  # type: ignore[untyped-decorator]
        async def handle_list_tools() -> list[types.Tool]:
            """List available tools."""
            pdf_path = {
                "type": "string",
                "description": (
                    "Local PDF file readable by the server. Use an absolute path or a path "
                    "relative to the server's working directory."
                ),
                "examples": ["tests/fixtures/document.pdf"],
            }
            # Early MCP 1.x versions accept annotations as extra fields on Tool.
            if TYPE_CHECKING or hasattr(types, "ToolAnnotations"):
                annotations = types.ToolAnnotations(readOnlyHint=True, openWorldHint=False)
            else:
                annotations = {"readOnlyHint": True, "openWorldHint": False}
            return [
                types.Tool(
                    name="get_pdf_object_tree",
                    description=(
                        "Inspect a local PDF's structure without modifying the file. Start with "
                        "pdf_path alone for the catalog, or use path='Pages.Count' for the page "
                        "count. The JSON result contains typed values. Lazy mode leaves references "
                        "unresolved. Use resolve_indirect_object to read one reference, or full "
                        "mode to include a potentially large map of referenced objects. Check "
                        "for an error field if the file cannot be read or a path is invalid."
                    ),
                    annotations=annotations,
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "pdf_path": pdf_path,
                            "object_id": {
                                "type": "string",
                                "description": (
                                    "Object number and generation separated by a space. "
                                    "Overrides path. Lazy mode returns the reference itself."
                                ),
                                "examples": ["2 0"],
                            },
                            "path": {
                                "type": "string",
                                "description": (
                                    "Dot-separated keys from the catalog, with zero-based "
                                    "array indices. Omit the leading slash on PDF keys."
                                ),
                                "examples": ["Pages.Count", "Pages.Kids.0"],
                            },
                            "mode": {
                                "type": "string",
                                "description": (
                                    "lazy returns result only. full adds indirect_objects "
                                    "keyed by object number and generation, e.g. '2-0'."
                                ),
                                "enum": ["lazy", "full"],
                                "default": "lazy",
                            },
                        },
                        "required": ["pdf_path"],
                    },
                ),
                types.Tool(
                    name="resolve_indirect_object",
                    description=(
                        "Read the object behind an indirect_ref in a local PDF without changing "
                        "the file. Use get_pdf_object_tree first if you only know a path. Pass "
                        "the reference's objnum and gennum with the same pdf_path. Omit gennum "
                        "when it is null. The JSON response contains object_id and content. "
                        "Start with shallow to inspect one object. Deep resolution can follow "
                        "links across the document and produce a large response. Check for an "
                        "error field if the file cannot be read or resolution fails."
                    ),
                    annotations=annotations,
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "pdf_path": pdf_path,
                            "objnum": {
                                "type": "integer",
                                "description": "Object number from the reference's objnum field.",
                                "examples": [2],
                            },
                            "gennum": {
                                "type": "integer",
                                "description": "Generation number. Omit for a null reference generation.",
                                "default": 0,
                            },
                            "depth": {
                                "type": "string",
                                "description": (
                                    "shallow leaves nested references in content. deep also "
                                    "returns their values in the indirect_objects map."
                                ),
                                "enum": ["shallow", "deep"],
                                "default": "shallow",
                            },
                        },
                        "required": ["pdf_path", "objnum"],
                    },
                ),
            ]

        @self.server.call_tool()  # type: ignore[untyped-decorator]
        async def handle_call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
            """Handle tool calls."""
            try:
                if name == "get_pdf_object_tree":
                    return await self._handle_get_pdf_object_tree(arguments)
                elif name == "resolve_indirect_object":
                    return await self._handle_resolve_indirect_object(arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except PDFMCPError as e:
                logger.error(f"PDF MCP error in {name}: {e.message}")
                error_response = {"error": e.message, "details": e.details, "tool": name}
                return [types.TextContent(type="text", text=json.dumps(error_response, indent=2))]
            except Exception as e:
                logger.error(f"Unexpected error in {name}: {e}")
                error_response = {"error": f"Internal server error: {str(e)}", "tool": name}
                return [types.TextContent(type="text", text=json.dumps(error_response, indent=2))]

    async def _handle_get_pdf_object_tree(
        self, arguments: dict[str, Any]
    ) -> list[types.TextContent]:
        """Handle get_pdf_object_tree tool calls."""
        pdf_path = arguments.get("pdf_path")
        object_id = arguments.get("object_id")
        path_arg = arguments.get("path")
        mode = arguments.get("mode", "lazy")

        if not pdf_path:
            raise ValueError("pdf_path is required")

        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        logger.info(f"Parsing PDF {pdf_path} in {mode} mode")

        if mode == "lazy":
            result = self.parser.parse_pdf_lazy(str(path), object_id, path_arg)
        else:
            result = self.parser.parse_pdf_full(str(path), object_id, path_arg)

        return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

    async def _handle_resolve_indirect_object(
        self, arguments: dict[str, Any]
    ) -> list[types.TextContent]:
        """Handle resolve_indirect_object tool calls."""
        pdf_path = arguments.get("pdf_path")
        objnum = arguments.get("objnum")
        gennum = arguments.get("gennum", 0)
        depth = arguments.get("depth", "shallow")

        if not pdf_path:
            raise ValueError("pdf_path is required")
        if objnum is None:
            raise ValueError("objnum is required")

        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        logger.info(f"Resolving object {objnum}-{gennum} from {pdf_path} with {depth} depth")

        result = self.parser.resolve_object(str(path), objnum, gennum, depth)

        return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

    async def run(self) -> None:
        """Run the MCP server."""
        logger.info("Starting PDF MCP server")

        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="nutrient-pdf-mcp",
                    server_version="1.0.1",
                    capabilities=ServerCapabilities(tools=types.ToolsCapability()),
                ),
            )


def create_server() -> PDFMCPServer:
    """Create and return a Nutrient PDF MCP server instance."""
    return PDFMCPServer()


async def async_main() -> None:
    """Async main entry point for the Nutrient PDF MCP Server."""
    server = create_server()
    await server.run()


def main() -> None:
    """Main entry point for the Nutrient PDF MCP Server."""
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
