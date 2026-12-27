"""Serves the built single page app, falling back to index.html for client-side routes."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

SERVER_PATH_PREFIXES = ("api", "mcp", "health")


def register_frontend_routes(app: FastAPI, dist_dir: Path) -> None:
    dist_root = dist_dir.resolve()

    @app.get("/{requested_path:path}", include_in_schema=False)
    def serve_frontend(requested_path: str) -> FileResponse:
        if requested_path.split("/")[0] in SERVER_PATH_PREFIXES:
            raise HTTPException(status_code=404)
        requested_file = (dist_root / requested_path).resolve()
        if requested_file.is_relative_to(dist_root) and requested_file.is_file():
            return FileResponse(requested_file)
        return FileResponse(dist_root / "index.html")
