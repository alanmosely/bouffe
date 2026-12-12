"""Bouffe ASGI entry point and compatibility interface for local tools."""

from bouffe.paths import data_directory
import sqlite3
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from bouffe import access, planning, recipes, shopping
from bouffe.archive import Archive
from bouffe.contract import check, entry
from bouffe.planning import Planner
from bouffe.shopping import ShoppingList
from bouffe.storage import Store, save

base = Path(__file__).resolve().parent


def create_app(store: Store) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    access.register(app, store)
    recipes.register(app, store)
    planning.register(app, store)
    shopping.register(app, store)
    app.get("/api/export")(Archive(store).export)

    @app.get("/api/health")
    def readiness():
        # Never create a replacement database in a health probe.
        path = (store.data / "library.sqlite").resolve()
        try:
            if not (base / "dist/index.html").is_file() or not store.assets.is_dir():
                raise OSError
            con = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=2)
            try:
                for table in (
                    "records",
                    "history",
                    "shopping",
                    "planner",
                    "sessions",
                    "jobs",
                ):
                    con.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone()
            finally:
                con.close()
        except (sqlite3.Error, OSError):
            return JSONResponse({"ready": False}, 503)
        return {"ready": True}

    @app.get("/")
    @app.get("/shopping")
    @app.get("/plan")
    @app.get("/recipe/{key}")
    @app.get("/review/{key}")
    def home(key: str = ""):
        return FileResponse(base / "dist/index.html")

    app.mount("/", StaticFiles(directory=base / "dist", check_dir=False))
    return app


store = Store(data_directory())
app = create_app(store)
db = store.db
archive = Archive(store)
export, restore = archive.export, archive.restore


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 3 and sys.argv[1] == "restore":
        restore(sys.argv[2])
    else:
        import uvicorn

        uvicorn.run(app, host="127.0.0.1", port=8077, proxy_headers=False)
