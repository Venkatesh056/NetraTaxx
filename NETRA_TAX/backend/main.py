"""Optional ASGI entry point for the same NetraTax application.

Run this instead of the Flask server, never as a second writer.
The shared WSGI application owns the model, sessions, pages and API routes.
"""
from contextlib import asynccontextmanager
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

from fastapi import FastAPI
from starlette.middleware.wsgi import WSGIMiddleware


def load_dashboard():
    path = Path(__file__).resolve().parents[2] / "tax-fraud-gnn" / "app.py"
    spec = spec_from_file_location("netra_dashboard", path)
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


dashboard = load_dashboard()


@asynccontextmanager
async def lifespan(application):
    dashboard.load_model_and_data()
    yield


app = FastAPI(title="NetraTax", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/", WSGIMiddleware(dashboard.app))
