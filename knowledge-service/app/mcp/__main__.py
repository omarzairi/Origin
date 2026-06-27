from app.dependencies import get_retriever
from app.mcp.server import build_mcp


def main() -> None:  # pragma: no cover - process entrypoint
    mcp = build_mcp(get_retriever())
    mcp.run(transport="streamable-http")


if __name__ == "__main__":  # pragma: no cover
    main()
