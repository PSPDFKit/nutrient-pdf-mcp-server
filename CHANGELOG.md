# Changelog

## Unreleased

- Check for Python dependency and GitHub Actions updates weekly with Dependabot.

## [1.0.1](https://github.com/PSPDFKit/nutrient-pdf-mcp-server/releases/tag/v1.0.1) (2026-12-14)

### Improvements

- Both inspection tools now advertise read-only behavior and explain how to
  follow a reference from the PDF catalog to its contents (#14).

### Fixes

- Follow generation-zero references in both lazy and full mode. Paths such as
  `Pages.Kids.0` now work when the page tree uses these references (#12).
- Keep the MCP Python SDK on 1.x so the server can register its tools at startup (#10).

### Maintenance

- Test the installed wheel over MCP stdio on Python 3.10, 3.11 and 3.12 (#10).
- Declare the server's Glama maintainer in `glama.json` (#11).
