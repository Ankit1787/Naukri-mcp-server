def main() -> None:
    """Start the MCP server from the installed console command."""
    import sys
    from pathlib import Path

    # uv's console-script launcher only adds its own bin directory to
    # sys.path. Add the project root so the repository's main.py module is
    # importable when this package is installed in editable mode by uv sync.
    project_root = Path(__file__).resolve().parents[2]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    from main import run_server

    run_server()
