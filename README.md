# Nutrient PDF MCP Server

> **A powerful Model Context Protocol server for LLM-driven PDF document analysis and exploration**

## Which MCP Server Should I Use?

| Server | Best for | Deployment | Core capabilities |
|---|---|---|---|
| [Nutrient DWS MCP Server](https://github.com/PSPDFKit/nutrient-dws-mcp-server) | Cloud document workflows | Nutrient-hosted API (API key) | Convert, OCR, redact, sign, extract, watermark, automation |
| [Nutrient Document Engine MCP Server](https://github.com/PSPDFKit/nutrient-document-engine-mcp-server) | Self-hosted document workflows | On-prem/private cloud | Document processing with deployment control and data residency |
| [Nutrient PDF MCP Server](https://github.com/PSPDFKit/nutrient-pdf-mcp-server) | Low-level PDF inspection/debugging | Local Python runtime | Object-tree exploration, indirect-object resolution, structural analysis |

You are in the **PDF MCP Server** repo. Choose this when you need low-level PDF object-tree inspection/debugging rather than end-to-end workflow automation.

- Ecosystem overview: [Nutrient AI Infrastructure](https://www.nutrient.io/ai/infrastructure/)
- Product landing page: [Nutrient MCP Server](https://www.nutrient.io/mcp-server-pdf-automation-llm/)

A [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server for investigating PDF object trees with lazy loading support. This tool allows LLMs to efficiently explore PDF document structure without overwhelming token limits.

## Features

- **Lazy Loading**: Explore PDF structure without loading entire object trees
- **Path Navigation**: Navigate through PDF objects using dot notation (e.g., `Pages.Kids.0`)
- **Selective Resolution**: Resolve specific indirect objects on demand
- **Token Efficient**: Massive reduction in response sizes compared to full tree dumps
- **Type Safe**: Comprehensive type hints and error handling

## Installation

### Optional `asdf` setup

You'll need `python` and `nodejs` installed on your machine. You can optionally use `asdf`.

- [Install and configure `asdf` version manager](https://asdf-vm.com/guide/getting-started.html)
- [Install `asdf` `nodejs` plugin](https://github.com/asdf-vm/asdf-nodejs)
- [Install `asdf` `python` plugin](https://github.com/asdf-community/asdf-python)

Finally install required tools with:

```sh
git clone https://github.com/PSPDFKit/nutrient-pdf-mcp-server.git
cd nutrient-pdf-mcp-server
asdf install

# Install pipx for Python
python -m pip install --user pipx
```

Proceed with the rest of the installation after that.

### Quick Start

```bash
git clone https://github.com/PSPDFKit/nutrient-pdf-mcp-server.git
cd nutrient-pdf-mcp-server
make install-dev  # Sets up development environment
```

This release requires `mcp>=1.0.0,<2`; MCP 2.x is not yet compatible.

### For Claude Code CLI

**Recommended: Build and Install**

```bash
pip install build
make build
pipx install dist/nutrient_pdf_mcp-1.0.1-py3-none-any.whl
claude mcp add nutrient-pdf-mcp nutrient-pdf-mcp
```

If using `asdf`, you might need to configure `pipx` with the following before running:

```sh
export PIPX_DEFAULT_PYTHON=$(asdf which python)
pipx install dist/nutrient_pdf_mcp-1.0.1-py3-none-any.whl
```

**Development Mode**

```bash
make install-dev
claude mcp add nutrient-pdf-mcp "$(pwd)/venv/bin/python" -m pdf_mcp.server
```

#### Manual Configuration

```json
{
  "mcpServers": {
    "nutrient-pdf-mcp": {
      "command": "python",
      "args": ["-m", "pdf_mcp.server"]
    }
  }
}
```

### Available Tools

#### `get_pdf_object_tree`

Start here to inspect the catalog or follow a path through a PDF. Both tools read a
local file without modifying it. Supply an absolute `pdf_path` or a path relative to
the server's working directory. These examples assume the repository root.

Use `pdf_path` alone for the catalog. To find the first child of the page tree, pass
the following arguments to `get_pdf_object_tree`.

```json
{
  "pdf_path": "tests/fixtures/document.pdf",
  "path": "Pages.Kids.0"
}
```

In the default `lazy` mode, the fixture returns a reference to the first page.

```json
{
  "result": { "type": "indirect_ref", "objnum": 2, "gennum": null }
}
```

Use `resolve_indirect_object` to inspect that page. If you need many objects,
`mode: "full"` adds an `indirect_objects` map keyed by IDs such as `"2-0"`.
For a known ID, `object_id: "2 0"` takes precedence over `path` and returns the
reference in `result`. In full mode, look up its content in the map.

#### `resolve_indirect_object`

Pass the same `pdf_path` and the reference's `objnum`. Copy a nonzero `gennum`
from the reference. If it is `null`, omit it so the server uses zero.

```json
{
  "pdf_path": "tests/fixtures/document.pdf",
  "objnum": 2
}
```

The response includes `object_id` (`"2-0"`) and `content`. The default `shallow`
depth leaves nested references in place. Use `depth: "deep"` to include their
values in `indirect_objects`. Links back to the page tree can make this response large.

Both tools return JSON as text. Check for an `error` field before reading the
result, especially if the file is unreadable or the requested path is missing.

### Command Line Usage

```bash
# Run the server
make serve

# Or run with debug logging
make serve-debug
```

## Architecture

### Core Components

- **`parser.py`**: Main PDF parsing logic with lazy loading support
- **`server.py`**: MCP server implementation
- **`types.py`**: Type definitions for PDF objects and responses
- **`exceptions.py`**: Custom exception classes

### Response Types

All PDF objects are serialized into a consistent JSON format:

```json
{
  "type": "dict",
  "value": {
    "/Type": { "type": "name", "value": "/Pages" },
    "/Kids": {
      "type": "array",
      "value": [{ "type": "indirect_ref", "objnum": 2, "gennum": null }]
    }
  }
}
```

### Token Efficiency

The lazy loading system provides massive token savings:

- **Lazy mode**: ~5-50 lines (minimal tokens)
- **Shallow resolution**: ~50-100 lines (reasonable tokens)
- **Deep resolution**: 500+ lines (use sparingly)

## Examples

### Path Navigation Examples

Use dot-separated dictionary keys without their leading slashes and zero-based
array indices. For `tests/fixtures/document.pdf`, try these `path` values.

| Path | Result |
| --- | --- |
| `Pages.Count` | Page count (2) |
| `Pages.Kids` | Array of child references |
| `Pages.Kids.0` | Reference to the first page in this file |
| `Pages.Kids.0.MediaBox.2` | Upper-right x coordinate (595) |

## Development

### Quick Start

```bash
# Set up development environment
make install-dev

# Run all quality checks (format, lint, typecheck, test)
make quality

# Or run individual commands
make test          # Run tests
make format        # Format code
make lint          # Run linter
make typecheck     # Type checking
```

### Project Structure

```
nutrient-pdf-mcp-server/
├── pdf_mcp/
│   ├── __init__.py
│   ├── server.py          # MCP server
│   ├── parser.py          # PDF parsing logic
│   ├── types.py           # Type definitions
│   └── exceptions.py      # Custom exceptions
├── tests/                 # Test suite
├── res/                   # Sample PDFs
├── pyproject.toml         # Project configuration
└── README.md
```

## Publishing to PyPI

```bash
# Build the package
make build

# Upload to test PyPI first
twine upload --repository testpypi dist/*

# Upload to production PyPI
twine upload dist/*
```

After publishing, users can install with:

```bash
pipx install nutrient-pdf-mcp
# or
pip install --user nutrient-pdf-mcp
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Ensure code quality checks pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Related Projects

- [Model Context Protocol](https://modelcontextprotocol.io)
- [PyPDF](https://pypdf.readthedocs.io/)
- [Claude Code](https://claude.ai/code)
