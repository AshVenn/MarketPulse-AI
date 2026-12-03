"""Export the compiled graph as a locally previewable Mermaid diagram."""

from .app.agents.workflow import build_graph
from .app.config import PROJECT_ROOT


def main() -> None:
    diagram = build_graph().get_graph().draw_mermaid()
    output = PROJECT_ROOT / "docs" / "agent-workflow.md"
    output.write_text(f"# Graphe d'orchestration MarketPulse AI\n\n```mermaid\n{diagram.rstrip()}\n```\n", encoding="utf-8")
    print(output.relative_to(PROJECT_ROOT))


if __name__ == "__main__":
    main()
