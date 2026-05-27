from __future__ import annotations

from datetime import datetime

import pandas as pd
from dash import Input, Output, State, callback

from app.components.geomap import build_geo_figure
from app.components.timeseries import build_timeseries_figure
from app.data_loader import load_catalog, load_dataset, load_town_centroids, shared_join_keys


def _catalog_map(catalog: list[dict]) -> dict[str, dict]:
    return {entry["dataset_id"]: entry for entry in catalog}


def _metric_for_entry(entry: dict) -> str | None:
    if entry.get("metric"):
        return entry["metric"]
    if entry.get("cleaner") == "hdb_resale":
        return "price"
    return None


def _prepare_timeseries(selected_ids: list[str], catalog: list[dict]) -> list[tuple[str, str, pd.DataFrame]]:
    frames: list[tuple[str, str, pd.DataFrame]] = []
    catalog_map = _catalog_map(catalog)
    for dataset_id in selected_ids:
        entry = catalog_map[dataset_id]
        metric = _metric_for_entry(entry)
        if not metric:
            continue
        df = load_dataset(dataset_id)
        if metric not in df.columns:
            continue
        if entry.get("cleaner") == "weather":
            subset = df[df["station_id"] == "NATIONAL"].copy()
        elif entry.get("cleaner") == "hdb_resale":
            subset = df.groupby("date", as_index=False)[metric].mean()
        else:
            subset = df.copy()
        if subset.empty:
            continue
        frames.append((entry.get("title", dataset_id), metric, subset))
    return frames


def _prepare_geo_points(selected_ids: list[str], catalog: list[dict], geo_metric: str | None) -> tuple[list[dict], str]:
    catalog_map = _catalog_map(catalog)
    points: list[dict] = []
    color_label = "Value"

    for dataset_id in selected_ids:
        entry = catalog_map[dataset_id]
        metric = geo_metric or _metric_for_entry(entry)
        if not metric:
            continue
        df = load_dataset(dataset_id)
        if metric not in df.columns:
            continue

        if entry.get("cleaner") == "weather":
            latest_date = df["date"].max()
            snapshot = df[(df["date"] == latest_date) & (df["station_id"] != "NATIONAL")].copy()
            for _, row in snapshot.iterrows():
                points.append(
                    {
                        "lat": row["location_latitude"],
                        "lon": row["location_longitude"],
                        "value": float(row[metric]),
                        "label": f"{row['station_name']} ({entry['title']})",
                    }
                )
            color_label = entry["columns"][0]["unit"] if entry.get("columns") else metric
        elif entry.get("cleaner") == "hdb_resale":
            centroids = load_town_centroids()
            for _, row in df.iterrows():
                town = row.get("town_slug")
                if town not in centroids:
                    continue
                points.append(
                    {
                        "lat": centroids[town]["lat"],
                        "lon": centroids[town]["lon"],
                        "value": float(row[metric]),
                        "label": f"{row['town']} ({row.get('flat_type', '')})",
                    }
                )
            color_label = "SGD"

    return points, color_label


def _render_metadata(selected_ids: list[str], catalog: list[dict], improved: bool) -> list:
    from dash import html

    blocks = []
    catalog_map = _catalog_map(catalog)
    for dataset_id in selected_ids:
        entry = catalog_map[dataset_id]
        blocks.append(html.H5(entry.get("title", dataset_id)))
        blocks.append(html.P(entry.get("description", "")))
        blocks.append(html.P(f"Agency: {entry.get('source_agency', 'Unknown')}", className="text-muted"))
        if improved:
            for column in entry.get("columns", []):
                blocks.append(
                    html.Div(
                        [
                            html.Strong(column["name"]),
                            html.Span(f" — {column.get('description', '')}"),
                            html.Span(
                                f" ({column.get('unit')})" if column.get("unit") else "",
                                className="text-muted",
                            ),
                        ],
                        className="mb-1",
                    )
                )
        else:
            try:
                import json
                from pathlib import Path

                meta_path = Path(__file__).resolve().parents[1] / "data" / "raw" / f"{dataset_id}_metadata.json"
                if meta_path.exists():
                    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
                    mapping = metadata.get("columnMetadata", {}).get("map", {})
                    for original, name in mapping.items():
                        blocks.append(html.Div(f"{name} ({original})", className="text-muted mb-1"))
            except Exception:
                blocks.append(html.P("Original metadata unavailable.", className="text-muted"))
        blocks.append(html.Hr())
    return blocks


def register_callbacks(app) -> None:
    @callback(
        Output("timeseries-chart", "figure"),
        Output("geo-chart", "figure"),
        Output("join-badge", "children"),
        Output("geo-metric", "options"),
        Output("geo-metric", "value"),
        Output("metadata-panel", "children"),
        Input("dataset-selector", "value"),
        Input("chart-options", "value"),
        Input("geo-metric", "value"),
        Input("metadata-toggle", "value"),
        Input("chat-dataset-store", "data"),
        State("catalog-store", "data"),
    )
    def refresh_charts(selected_ids, chart_options, geo_metric, improved_metadata, chat_selection, catalog):
        from dash import html
        import dash_bootstrap_components as dbc

        if chat_selection:
            selected_ids = chat_selection

        selected_ids = selected_ids or []
        catalog = catalog or load_catalog()
        dual_axis = "dual" in (chart_options or [])

        series_frames = _prepare_timeseries(selected_ids, catalog)
        ts_fig = build_timeseries_figure(series_frames, dual_axis=dual_axis)

        geo_options = []
        catalog_map = _catalog_map(catalog)
        for dataset_id in selected_ids:
            entry = catalog_map[dataset_id]
            metric = _metric_for_entry(entry)
            if metric:
                geo_options.append({"label": f"{entry.get('title')} — {metric}", "value": metric})
        if geo_metric not in [option["value"] for option in geo_options]:
            geo_metric = geo_options[0]["value"] if geo_options else None

        points, color_label = _prepare_geo_points(selected_ids, catalog, geo_metric)
        geo_fig = build_geo_figure(points, color_label=color_label)

        shared = shared_join_keys(selected_ids, catalog)
        if len(selected_ids) < 2:
            join_badge = dbc.Badge("Select 2+ datasets to check join compatibility", color="secondary")
        elif shared:
            join_badge = dbc.Badge(f"Compatible join keys: {', '.join(shared)}", color="success")
        else:
            join_badge = dbc.Badge("No shared join keys — charts show independent series", color="warning")

        metadata = _render_metadata(selected_ids, catalog, improved_metadata)
        return ts_fig, geo_fig, join_badge, geo_options, geo_metric, metadata

    @callback(
        Output("chat-response", "children"),
        Output("chat-dataset-store", "data"),
        Input("chat-submit", "n_clicks"),
        State("chat-input", "value"),
        State("catalog-store", "data"),
        prevent_initial_call=True,
    )
    def handle_chat(n_clicks, message, catalog):
        from dash import html

        if not message:
            return html.P("Enter a question to get dataset suggestions.", className="text-muted"), None

        try:
            from ai.assistant import suggest_datasets

            result = suggest_datasets(message, catalog or load_catalog())
            response = html.Div(
                [
                    html.P(result["answer"]),
                    html.Ul([html.Li(item) for item in result.get("suggested_titles", [])]),
                    html.P(result.get("action_note", ""), className="text-muted"),
                ]
            )
            return response, result.get("dataset_ids")
        except Exception as exc:
            return html.P(f"Assistant unavailable: {exc}", className="text-danger"), None
