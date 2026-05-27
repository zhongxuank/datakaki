from __future__ import annotations

import plotly.graph_objects as go


def build_geo_figure(
    points: list[dict],
    *,
    title: str = "Geographic View",
    color_label: str = "Value",
) -> go.Figure:
    fig = go.Figure()
    if not points:
        fig.update_layout(title=title, template="plotly_white", height=420)
        return fig

    lats = [point["lat"] for point in points]
    lons = [point["lon"] for point in points]
    values = [point["value"] for point in points]
    labels = [point["label"] for point in points]

    fig.add_trace(
        go.Scattergeo(
            lon=lons,
            lat=lats,
            text=labels,
            mode="markers",
            marker=dict(
                size=[max(8, min(28, value / max(values) * 24)) if max(values) else 10 for value in values],
                color=values,
                colorscale="Viridis",
                colorbar=dict(title=color_label),
                line=dict(width=0.5, color="white"),
            ),
            hovertemplate="%{text}<br>%{marker.color:.2f}<extra></extra>",
        )
    )

    fig.update_layout(
        title=title,
        template="plotly_white",
        height=420,
        margin=dict(l=0, r=0, t=60, b=0),
        geo=dict(
            scope="asia",
            center=dict(lat=1.3521, lon=103.8198),
            projection_scale=120,
            showland=True,
            landcolor="#f3f4f6",
            showcountries=True,
            countrycolor="#cbd5e1",
            showlakes=False,
        ),
    )
    return fig
