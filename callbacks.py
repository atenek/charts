from collections import defaultdict
from pathlib import Path

import dash
from dash import Input, Output, State, callback, ctx, no_update, html, dcc
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd

import session
from layout import _SIDEBAR_W

DATA_DIR = Path("data")

# Plotly default palette (×2 so we never run out for 32 columns)
_COLORS = [
    "#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A",
    "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52",
    "#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A",
    "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52",
]

_df_cache: dict[str, pd.DataFrame] = {}


def _get_df(filename: str) -> pd.DataFrame:
    if filename not in _df_cache:
        _df_cache[filename] = pd.read_csv(DATA_DIR / filename)
    return _df_cache[filename]


def _scan_files() -> list[dict]:
    return [
        {"label": f.name, "value": f.name}
        for f in sorted(DATA_DIR.glob("*.csv"))
    ]


# ── 1. Refresh / init file list ───────────────────────────────────────────────
@callback(
    Output("dd-file", "options"),
    Input("btn-refresh-files", "n_clicks"),
    Input("interval-init", "n_intervals"),
)
def refresh_files(_clicks, _init):
    return _scan_files()


# ── 2. File selected ──────────────────────────────────────────────────────────
@callback(
    Output("store-selected-file", "data"),
    Output("dd-xaxis", "options"),
    Output("file-info", "children"),
    Input("dd-file", "value"),
    prevent_initial_call=True,
)
def on_file_selected(filename):
    if not filename:
        return no_update, [], ""
    df = _get_df(filename)
    col_opts = [{"label": c, "value": c} for c in df.columns]
    info = f"{len(df):,} строк × {len(df.columns)} столбцов"
    return filename, col_opts, info


# ── 3. Column search / filter ─────────────────────────────────────────────────
@callback(
    Output("checklist-cols", "options"),
    Input("store-selected-file", "data"),
    Input("input-col-search", "value"),
)
def update_col_list(filename, search):
    if not filename:
        return []
    df = _get_df(filename)
    cols = list(df.columns)
    if search:
        q = search.strip().lower()
        cols = [c for c in cols if q in c.lower()]
    return [{"label": c, "value": c} for c in cols]


# ── 4. Clear checklist selection ──────────────────────────────────────────────
@callback(
    Output("checklist-cols", "value"),
    Input("btn-clear-selection", "n_clicks"),
    prevent_initial_call=True,
)
def clear_selection(_):
    return []


# ── 5. X-axis column → store ──────────────────────────────────────────────────
@callback(
    Output("store-x-column", "data"),
    Input("dd-xaxis", "value"),
)
def store_x_column(val):
    return val


# ── 6. Add / clear columns in config table ───────────────────────────────────
@callback(
    Output("table-column-config", "data"),
    Output("table-hint", "style"),
    Input("btn-add-cols", "n_clicks"),
    Input("btn-clear-all", "n_clicks"),
    State("checklist-cols", "value"),
    State("table-column-config", "data"),
    prevent_initial_call=True,
)
def modify_table(_add, _clear, selected_cols, current_data):
    triggered = ctx.triggered_id

    if triggered == "btn-clear-all":
        return [], {"display": "block"}

    if triggered == "btn-add-cols":
        if not selected_cols:
            return no_update, no_update
        current_data = current_data or []
        existing = {r["col"] for r in current_data}
        offset = len(current_data)
        new_rows = [
            {
                "col": col,
                "chart": 1,
                "type": "line",
                "color": _COLORS[(offset + i) % len(_COLORS)],
                "yaxis": "left",
                "visible": "yes",
            }
            for i, col in enumerate(selected_cols)
            if col not in existing
        ]
        merged = current_data + new_rows
        hint_style = {"display": "none"} if merged else {"display": "block"}
        return merged, hint_style

    return no_update, no_update


# ── 7. Render charts ──────────────────────────────────────────────────────────
@callback(
    Output("charts-container", "children"),
    Input("table-column-config", "data"),
    Input("store-x-column", "data"),
    Input("store-selected-file", "data"),
)
def render_charts(table_data, x_col, filename):
    if not table_data or not filename:
        return html.P(
            "Загрузите файл и добавьте столбцы через боковую панель.",
            className="text-muted mt-2",
            style={"fontSize": "14px"},
        )

    df = _get_df(filename)
    x = df[x_col] if (x_col and x_col in df.columns) else df.index

    # Group visible rows by chart number
    charts: dict[int, list] = defaultdict(list)
    for row in table_data:
        if row.get("visible", "yes") == "yes":
            try:
                charts[int(row["chart"])].append(row)
            except (ValueError, TypeError):
                pass

    if not charts:
        return html.P("Нет видимых столбцов.", className="text-muted mt-2")

    cards = []
    for chart_num in sorted(charts.keys()):
        rows = charts[chart_num]
        fig = go.Figure()
        has_right_axis = any(r.get("yaxis") == "right" for r in rows)

        for row in rows:
            col = row["col"]
            if col not in df.columns:
                continue

            y = df[col]
            ltype = row.get("type", "line")
            color = row.get("color") or None
            yref = "y2" if row.get("yaxis") == "right" else "y"

            if ltype == "scatter":
                trace = go.Scatter(
                    x=x, y=y, name=col, mode="markers",
                    marker=dict(color=color, size=5), yaxis=yref,
                )
            elif ltype == "bar":
                trace = go.Bar(
                    x=x, y=y, name=col,
                    marker_color=color, yaxis=yref,
                )
            elif ltype == "area":
                trace = go.Scatter(
                    x=x, y=y, name=col, mode="lines",
                    fill="tozeroy", line=dict(color=color, width=1.5),
                    yaxis=yref,
                )
            else:  # line (default)
                trace = go.Scatter(
                    x=x, y=y, name=col, mode="lines",
                    line=dict(color=color, width=1.5), yaxis=yref,
                )
            fig.add_trace(trace)

        layout_kw: dict = dict(
            title=dict(text=f"График {chart_num}", font=dict(size=14)),
            height=380,
            margin=dict(l=60, r=80 if has_right_axis else 40, t=45, b=50),
            uirevision=f"chart-{chart_num}",
            hovermode="x unified",
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02,
                xanchor="right", x=1, font=dict(size=11),
            ),
            template="plotly_white",
        )
        if has_right_axis:
            layout_kw["yaxis2"] = dict(overlaying="y", side="right", showgrid=False)

        fig.update_layout(**layout_kw)

        cards.append(
            dbc.Card(
                dbc.CardBody(
                    dcc.Graph(
                        id={"type": "chart", "index": chart_num},
                        figure=fig,
                        config={
                            "scrollZoom": True,
                            "displayModeBar": True,
                            "modeBarButtonsToRemove": ["lasso2d", "select2d"],
                        },
                        style={"height": "390px"},
                    )
                ),
                className="mb-3 shadow-sm",
            )
        )

    return cards


# ── 8. Auto-save session on any config change ─────────────────────────────────
@callback(
    Output("store-session-dummy", "data"),
    Input("table-column-config", "data"),
    Input("store-selected-file", "data"),
    Input("store-x-column", "data"),
    prevent_initial_call=True,
)
def autosave_session(table_data, filename, x_col):
    session.save({
        "filename": filename,
        "x_col": x_col,
        "table_data": table_data or [],
    })
    return dash.no_update


# ── 9. Init: open restore modal if session exists ────────────────────────────
@callback(
    Output("modal-restore", "is_open"),
    Input("interval-init", "n_intervals"),
)
def check_session_on_init(n):
    if n == 0:
        return False
    return session.load() is not None


# ── 10. Handle restore / dismiss ──────────────────────────────────────────────
@callback(
    Output("dd-file", "value"),
    Output("table-column-config", "data", allow_duplicate=True),
    Output("table-hint", "style", allow_duplicate=True),
    Output("dd-xaxis", "value"),
    Output("modal-restore", "is_open", allow_duplicate=True),
    Input("btn-restore-yes", "n_clicks"),
    Input("btn-restore-no", "n_clicks"),
    prevent_initial_call=True,
)
def handle_restore(_yes, _no):
    if ctx.triggered_id == "btn-restore-no":
        return no_update, no_update, no_update, no_update, False

    state = session.load()
    if not state:
        return no_update, no_update, no_update, no_update, False

    table_data = state.get("table_data", [])
    hint_style = {"display": "none"} if table_data else {"display": "block"}

    return (
        state.get("filename"),
        table_data,
        hint_style,
        state.get("x_col"),
        False,
    )


# ── 11. Toggle sidebar state ───────────────────────────────────────────────────
@callback(
    Output("store-sidebar-open", "data"),
    Input("btn-toggle-sidebar", "n_clicks"),
    State("store-sidebar-open", "data"),
    prevent_initial_call=True,
)
def toggle_sidebar_store(_, is_open):
    return not is_open


# ── 12. Apply sidebar open/closed to DOM ──────────────────────────────────────
@callback(
    Output("sidebar-panel", "style"),
    Output("sidebar-toggle-wrapper", "style"),
    Output("btn-toggle-sidebar", "children"),
    Output("main-content", "style"),
    Input("store-sidebar-open", "data"),
)
def apply_sidebar_state(is_open):
    w = _SIDEBAR_W
    if is_open:
        return (
            {
                "position": "fixed", "left": 0, "top": 0, "height": "100vh",
                "width": f"{w}px", "zIndex": 100,
                "borderRight": "1px solid #dee2e6", "background": "#f8f9fa",
            },
            {
                "position": "fixed", "left": f"{w}px", "top": "50%",
                "transform": "translateY(-50%)", "zIndex": 200,
            },
            "◀",
            {"marginLeft": f"{w + 8}px", "padding": "20px 24px"},
        )
    else:
        return (
            {
                "position": "fixed", "left": 0, "top": 0, "height": "100vh",
                "width": "0px", "zIndex": 100,
                "borderRight": "none", "background": "#f8f9fa",
            },
            {
                "position": "fixed", "left": "0px", "top": "50%",
                "transform": "translateY(-50%)", "zIndex": 200,
            },
            "▶",
            {"marginLeft": "8px", "padding": "20px 24px"},
        )


# ── 13. Toggle config-table panel ─────────────────────────────────────────────
@callback(
    Output("collapse-config", "is_open"),
    Output("btn-toggle-config", "children"),
    Input("btn-toggle-config", "n_clicks"),
    State("collapse-config", "is_open"),
    prevent_initial_call=True,
)
def toggle_config(_, is_open):
    new_open = not is_open
    return new_open, "▲" if new_open else "▼"
