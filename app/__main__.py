"""Dev server with reload: uv run python -m app"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        reload=True,
        reload_includes=["*.py", "*.md", "*.html"],
    )
