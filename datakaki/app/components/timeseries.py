from __future__ import annotations

import plotly.graph_objects as go


def build_timeseries_figure(
    series_frames: list[tuple[str, str, object]],
    *,
    dual_axis: bool = False,
) -> go.Figure:
    fig = go.Figure()
    if not series_frames:
        fig.update_layout(
            title="Select one or more datasets to compare",
            template="plotly_white",
            height=420,
        )
        return fig

    secondary_added = False
    for label, metric, frame in series_frames:
        frame = frame.sort_values("date")
        yaxis = "y"
        if dual_axis and metric.endswith("_c") and secondary_added is False and len(series_frames) > 1:
            yaxis = "y2"
            secondary_added = True
        elif dual_axis and not metric.endswith("_c"):
            yaxis = "y"

        fig.add_trace(
            go.Scatter(
                x=frame["date"],
                y=frame[metric],
                mode="lines+markers",
                name=label,
                yaxis=yaxis,
                hovertemplate="%{x|%Y-%m-%d}<br>%{y:.2f}<extra>" + label + "</extra>",
            )
        )

    layout = dict(
        title="Time Series Comparison",
        template="plotly_white",
        height=420,
        margin=dict(l=40, r=40, t=60, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        xaxis=dict(title="Date"),
        yaxis=dict(title="Primary metric"),
    )
    if dual_axis and secondary_added:
        layout["yaxis2"] = dict(title="Secondary metric", overlaying="y", side="right")
    fig.update_layout(**layout)
    return fig
