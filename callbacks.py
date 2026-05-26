import copy
from pathlib import Path

import dash
from dash import Input, Output, State, callback, ctx, no_update, html, dcc, ALL
import dash_bootstrap_components as dbc
from dash import dash_table
import plotly.graph_objects as go
import pandas as pd

import session
from layout import CHART_COL_COLUMNS, CHART_COL_DROPDOWN

DATA_DIR = Path("data")

_COLORS = [
    "#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A",
    "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52",
    "#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A",
    "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52",
]

_df_cache: dict[str, pd.DataFrame] = {}


def _get_df(filename: str | None) -> pd.DataFrame | None:
    if not filename:
        return None
    if filename not in _df_cache:
        path = DATA_DIR / filename
        if not path.exists():
            return None
        _df_cache[filename] = pd.read_csv(path)
    return _df_cache[filename]


def _scan_files() -> list[dict]:
    return [{"label": f.name, "value": f.name} for f in sorted(DATA_DIR.glob("*.csv"))]


def _val_by_index(vals: list, ids: list[dict], target) -> object:
    for v, d in zip(vals, ids):
        if d["index"] == target:
            return v
    return None


def _normalize(row: dict) -> dict:
    return {
        "col":   row.get("col", ""),
        "type":  row.get("type", "line"),
        "color": row.get("color", _COLORS[0]),
        "yaxis": row.get("yaxis", "left"),
    }


def _build_figure(chart: dict, df: pd.DataFrame, x) -> go.Figure:
    fig = go.Figure()
    valid = set(df.columns)
    has_right = any(c.get("yaxis") == "right" for c in chart["cols"])

    for cfg in chart["cols"]:
        col = cfg["col"]
        if col not in valid:
            continue
        y     = df[col]
        ltype = cfg.get("type", "line")
        color = cfg.get("color") or None
        yref  = "y2" if cfg.get("yaxis") == "right" else "y"

        if ltype == "scatter":
            t = go.Scatter(x=x, y=y, name=col, mode="markers",
                           marker=dict(color=color, size=5), yaxis=yref)
        elif ltype == "bar":
            t = go.Bar(x=x, y=y, name=col, marker_color=color, yaxis=yref)
        elif ltype == "area":
            t = go.Scatter(x=x, y=y, name=col, mode="lines", fill="tozeroy",
                           line=dict(color=color, width=1.5), yaxis=yref)
        else:
            t = go.Scatter(x=x, y=y, name=col, mode="lines",
                           line=dict(color=color, width=1.5), yaxis=yref)
        fig.add_trace(t)

    kw: dict = dict(
        title=dict(text=chart.get("title", ""), font=dict(size=14)),
        height=360,
        margin=dict(l=60, r=80 if has_right else 40, t=45, b=50),
        uirevision=f"chart-{chart['id']}",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1, font=dict(size=11)),
        template="plotly_white",
    )
    if has_right:
        kw["yaxis2"] = dict(overlaying="y", side="right", showgrid=False)
    fig.update_layout(**kw)
    return fig


def _empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        template="plotly_white",
        height=260,
        margin=dict(l=40, r=40, t=30, b=30),
        annotations=[dict(
            text=message, xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#aaa"),
        )],
    )
    return fig


def _build_card(chart: dict, col_options: list, valid_cols: set,
                df: pd.DataFrame | None, x) -> dbc.Card:
    cid   = chart["id"]
    title = chart.get("title", f"График {cid}")
    vcols = [c for c in chart["cols"] if c["col"] in valid_cols]
    sel   = [c["col"] for c in vcols]

    if df is not None and x is not None and vcols:
        fig = _build_figure({**chart, "cols": vcols}, df, x)
    else:
        msg = "Выберите столбцы для отображения" if df is not None else "Загрузите файл данных"
        fig = _empty_figure(msg)

    settings = dash_table.DataTable(
        id={"type": "chart-table", "index": cid},
        columns=CHART_COL_COLUMNS,
        dropdown=CHART_COL_DROPDOWN,
        data=vcols,
        editable=True,
        style_table={"overflowX": "auto"},
        style_cell={"padding": "3px 8px", "fontSize": "12px", "fontFamily": "inherit"},
        style_header={"fontWeight": "bold", "backgroundColor": "#f1f3f5", "fontSize": "11px"},
        page_action="none",
    ) if vcols else html.Div()

    return dbc.Card(
        [
            dbc.CardHeader(
                dbc.Row(
                    [
                        dbc.Col(
                            dbc.Input(
                                id={"type": "chart-title", "index": cid},
                                value=title,
                                placeholder="Название графика",
                                size="sm",
                                style={"fontWeight": "600"},
                            ),
                            width=10,
                        ),
                        dbc.Col(
                            dbc.Button(
                                "✕",
                                id={"type": "chart-delete", "index": cid},
                                color="danger", outline=True, size="sm",
                                title="Удалить график",
                            ),
                            width=2,
                            className="text-end",
                        ),
                    ],
                    className="align-items-center g-1",
                )
            ),
            dbc.CardBody(
                [
                    html.Label("Столбцы данных:",
                               className="small text-muted fw-bold mb-1"),
                    dcc.Dropdown(
                        id={"type": "chart-cols", "index": cid},
                        options=col_options,
                        value=sel,
                        multi=True,
                        placeholder="Выберите столбцы..." if df is not None else "Сначала загрузите файл",
                        disabled=(df is None),
                        className="mb-2",
                        style={"fontSize": "13px"},
                    ),
                    html.Div(settings, className="mb-2"),
                    dcc.Graph(
                        id={"type": "chart-graph", "index": cid},
                        figure=fig,
                        config={
                            "scrollZoom": True,
                            "displayModeBar": True,
                            "modeBarButtonsToRemove": ["lasso2d", "select2d"],
                        },
                        style={"height": "370px"},
                    ),
                ]
            ),
        ],
        className="mb-4 shadow-sm",
    )


# ── 1. Refresh file list ───────────────────────────────────────────────────────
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
    if df is None:
        return no_update, [], "Файл не найден"
    col_opts = [{"label": c, "value": c} for c in df.columns]
    info = f"{len(df):,} строк × {len(df.columns)} столбцов"
    return filename, col_opts, info


# ── 3. X-axis → store ─────────────────────────────────────────────────────────
@callback(
    Output("store-x-column", "data"),
    Input("dd-xaxis", "value"),
)
def store_x_column(val):
    return val


# ── 4. Central state: update store-charts from any card control ───────────────
@callback(
    Output("store-charts", "data"),
    Input({"type": "chart-cols",   "index": ALL}, "value"),
    Input({"type": "chart-table",  "index": ALL}, "data"),
    Input({"type": "chart-title",  "index": ALL}, "value"),
    Input({"type": "chart-delete", "index": ALL}, "n_clicks"),
    Input("btn-add-chart", "n_clicks"),
    State("store-charts", "data"),
    State({"type": "chart-cols",   "index": ALL}, "id"),
    State({"type": "chart-table",  "index": ALL}, "id"),
    State({"type": "chart-title",  "index": ALL}, "id"),
    State({"type": "chart-delete", "index": ALL}, "id"),
    prevent_initial_call=True,
)
def update_charts_store(
    cols_vals, table_datas, title_vals, delete_clicks, _add,
    charts, cols_ids, table_ids, title_ids, delete_ids,
):
    triggered = ctx.triggered_id
    if triggered is None:
        return no_update

    charts   = copy.deepcopy(charts or [])
    original = copy.deepcopy(charts)

    # ── Add new chart ──────────────────────────────────────────────────────────
    if triggered == "btn-add-chart":
        next_id = max((c["id"] for c in charts), default=0) + 1
        charts.append({"id": next_id, "title": f"График {next_id}", "cols": []})
        return charts

    if not isinstance(triggered, dict):
        return no_update

    t_type  = triggered["type"]
    t_index = triggered["index"]

    # ── Delete chart ───────────────────────────────────────────────────────────
    if t_type == "chart-delete":
        if not _val_by_index(delete_clicks, delete_ids, t_index):
            return no_update
        charts = [c for c in charts if c["id"] != t_index]
        return charts

    chart = next((c for c in charts if c["id"] == t_index), None)
    if chart is None:
        return no_update

    # ── Column selection changed ───────────────────────────────────────────────
    if t_type == "chart-cols":
        selected = _val_by_index(cols_vals, cols_ids, t_index) or []
        existing = {r["col"]: r for r in chart["cols"]}
        color_base = sum(len(c["cols"]) for c in charts if c["id"] != t_index)
        new_cols = []
        for j, col in enumerate(selected):
            new_cols.append(
                existing[col] if col in existing
                else {
                    "col":   col,
                    "type":  "line",
                    "color": _COLORS[(color_base + j) % len(_COLORS)],
                    "yaxis": "left",
                }
            )
        chart["cols"] = new_cols

    # ── Per-column settings (type / color / yaxis) ────────────────────────────
    elif t_type == "chart-table":
        tdata = _val_by_index(table_datas, table_ids, t_index) or []
        chart["cols"] = [_normalize(r) for r in tdata]

    # ── Title changed ─────────────────────────────────────────────────────────
    elif t_type == "chart-title":
        chart["title"] = _val_by_index(title_vals, title_ids, t_index) \
                         or f"График {t_index}"

    # Loop prevention: don't propagate if nothing actually changed
    if charts == original:
        return no_update
    return charts


# ── 5. Render all chart cards from store ──────────────────────────────────────
@callback(
    Output("charts-container", "children"),
    Input("store-charts", "data"),
    Input("store-selected-file", "data"),
    Input("store-x-column", "data"),
)
def render_chart_cards(charts, filename, x_col):
    charts = charts or []
    df     = _get_df(filename)

    col_options = ([{"label": c, "value": c} for c in df.columns] if df is not None else [])
    valid_cols  = set(df.columns) if df is not None else set()

    if df is not None and x_col and x_col in df.columns:
        x = df[x_col]
    elif df is not None:
        x = df.index
    else:
        x = None

    if not charts:
        return html.P(
            'Нажмите "+ Новый график" чтобы добавить график.',
            className="text-muted mt-3",
        )

    return [_build_card(ch, col_options, valid_cols, df, x) for ch in charts]


# ── 6. Auto-save session ──────────────────────────────────────────────────────
@callback(
    Output("store-session-dummy", "data"),
    Input("store-charts", "data"),
    Input("store-selected-file", "data"),
    Input("store-x-column", "data"),
    prevent_initial_call=True,
)
def autosave_session(charts, filename, x_col):
    session.save({"filename": filename, "x_col": x_col, "charts": charts or []})
    return dash.no_update


# ── 7. Init: open restore modal if session exists ────────────────────────────
@callback(
    Output("modal-restore", "is_open"),
    Input("interval-init", "n_intervals"),
)
def check_session_on_init(n):
    if n == 0:
        return False
    return session.load() is not None


# ── 8. Restore or dismiss ─────────────────────────────────────────────────────
@callback(
    Output("dd-file", "value"),
    Output("store-charts", "data", allow_duplicate=True),
    Output("dd-xaxis", "value"),
    Output("modal-restore", "is_open", allow_duplicate=True),
    Input("btn-restore-yes", "n_clicks"),
    Input("btn-restore-no", "n_clicks"),
    prevent_initial_call=True,
)
def handle_restore(_yes, _no):
    if ctx.triggered_id == "btn-restore-no":
        return no_update, no_update, no_update, False
    state = session.load()
    if not state:
        return no_update, no_update, no_update, False
    return state.get("filename"), state.get("charts", []), state.get("x_col"), False
