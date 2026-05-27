from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import dcc, html

from app.data_loader import dataset_options, load_catalog

CATALOG = load_catalog()
OPTIONS = dataset_options(CATALOG)
DEFAULT_SELECTION = [entry["dataset_id"] for entry in CATALOG[:2]]


def metadata_panel() -> html.Div:
    return html.Div(
        [
            dbc.Switch(id="metadata-toggle", value=True, label="Show improved metadata"),
            html.Div(id="metadata-panel", className="metadata-panel mt-3"),
        ]
    )


def layout() -> dbc.Container:
    return dbc.Container(
        [
            dbc.Row(
                dbc.Col(
                    [
                        html.H2("data.gov.sg PoC — Explore & Compare", className="app-title"),
                        html.P(
                            "Curated datasets with richer metadata, join keys, and interactive comparison.",
                            className="text-muted",
                        ),
                    ]
                ),
                className="mb-3",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.H5("Datasets"),
                            dcc.Checklist(
                                id="dataset-selector",
                                options=OPTIONS,
                                value=DEFAULT_SELECTION,
                                className="dataset-checklist",
                            ),
                            html.Hr(),
                            html.H6("Join compatibility"),
                            html.Div(id="join-badge"),
                            html.Hr(),
                            html.H6("Options"),
                            dbc.Checklist(
                                options=[{"label": " Dual y-axis when units differ", "value": "dual"}],
                                value=["dual"],
                                id="chart-options",
                                switch=True,
                            ),
                            dcc.Dropdown(
                                id="geo-metric",
                                placeholder="Geo metric (latest snapshot)",
                                className="mt-3",
                            ),
                            html.Hr(),
                            html.H6("AI Assistant"),
                            dcc.Textarea(
                                id="chat-input",
                                placeholder="Ask: compare rainfall and temperature in Singapore...",
                                style={"width": "100%", "height": 80},
                            ),
                            dbc.Button("Ask", id="chat-submit", color="primary", className="mt-2"),
                            html.Div(id="chat-response", className="chat-response mt-2"),
                        ],
                        md=3,
                        className="sidebar",
                    ),
                    dbc.Col(
                        [
                            dcc.Graph(id="timeseries-chart"),
                            dcc.Graph(id="geo-chart"),
                            metadata_panel(),
                        ],
                        md=9,
                    ),
                ]
            ),
            dcc.Store(id="catalog-store", data=CATALOG),
            dcc.Store(id="chat-dataset-store"),
        ],
        fluid=True,
        className="py-4",
    )
