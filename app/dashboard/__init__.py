
import dash
import dash_bootstrap_components as dbc
from fastapi import FastAPI
from .layout import create_layout
from .callbacks import register_callbacks

def init_dashboard(server: FastAPI = None):
    """
    Initialize the Dash application.
    """
    app = dash.Dash(
        __name__,
        requests_pathname_prefix="/dashboard/",
        routes_pathname_prefix="/",
        external_stylesheets=[dbc.themes.DARKLY],
        suppress_callback_exceptions=True,
        meta_tags=[
            {"name": "viewport", "content": "width=device-width, initial-scale=1"}
        ]
    )

    # Set the layout
    app.layout = create_layout()

    # Register callbacks
    register_callbacks(app)

    return app
