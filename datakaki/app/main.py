from __future__ import annotations

import dash
import dash_bootstrap_components as dbc

from app.callbacks import register_callbacks
from app.layout import layout

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    suppress_callback_exceptions=True,
    title="datakaki — data.gov.sg PoC",
)
server = app.server
app.layout = layout()
register_callbacks(app)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8050)
