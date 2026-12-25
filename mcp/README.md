# MCP server

[`cdisc_for_all_mcp.py`](cdisc_for_all_mcp.py) lets an AI assistant query the published graphs. It runs on your own computer (stdio). At the first tool call it downloads the graphs from the Pages site to `~/cdisc-for-all-data/` (about 160 MB, once, SHA-256 checked) and loads them into Oxigraph. No sign-in content.

## Tools

| Tool | What it does |
|---|---|
| `find_test` | text to the C-codes of SDTM CT tests |
| `search` | one text over CT terms, BCs, Dataset Specializations and NCIt synonyms. No row means not found in the pinned release ([cookbook recipe 15](../examples/cookbook/README.md)) |
| `test_concept` | the test concept graph of a C-code. `compact=True` leaves out the NCIt ancestors, the code–CUI map rows and the NCIt definitions, and returns Turtle with the cookbook prefixes |
| `dss_summary` | the Dataset Specializations that assign a test, one row per Specialization and variable that carries a value. `by="bc"` adds those of the test's BC |
| `describe` | every triple of one IRI, in and out |
| `sparql` | any read-only query |

Resources: `llms.txt`, `catalog.ttl`, `schema/vocabulary.ttl`, `schema/links.yaml`.

## Set up in Claude Desktop

1. Install [uv](https://docs.astral.sh/uv/).
2. Run `which uv` in the Terminal. Claude Desktop does not see the Terminal's PATH, so it needs the full path (with Homebrew on a Mac: `/opt/homebrew/bin/uv`).
3. Add the server under `mcpServers` in the configuration file (on a Mac `~/Library/Application Support/Claude/claude_desktop_config.json`):

       {"mcpServers": {"cdisc-for-all": {"command": "/opt/homebrew/bin/uv", "args": ["run", "https://kerfors.github.io/cdisc-for-all/mcp/cdisc_for_all_mcp.py"]}}}

4. Restart Claude Desktop.

Without uv: in a venv with `pip install mcp==2.3.0 pyoxigraph==0.5.13`, the command is the venv's `python` and the argument is the path of the downloaded script.

## Where a local server cannot run

In a web chat or a cloud workspace, the same answers come from a clone: the [cookbook](../examples/cookbook/README.md) recipes in any SPARQL store or with `python examples/cookbook/run.py`, and the search with `python examples/search_text.py "text"`.
