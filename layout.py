from dash import dcc, html, dash_table
import dash_bootstrap_components as dbc

CHART_NUMS = [{"label": str(i), "value": i} for i in range(1, 17)]

LINE_TYPES = [
    {"label": "Линия", "value": "line"},
    {"label": "Столбцы", "value": "bar"},
    {"label": "Точки", "value": "scatter"},
    {"label": "Область", "value": "area"},
]

Y_AXES = [
    {"label": "Левая", "value": "left"},
    {"label": "Правая", "value": "right"},
]

VISIBLE_OPTS = [
    {"label": "Да", "value": "yes"},
    {"label": "Нет", "value": "no"},
]

TABLE_COLUMNS = [
    {"name": "Столбец",   "id": "col",     "editable": False},
    {"name": "График №",  "id": "chart",   "editable": True, "presentation": "dropdown"},
    {"name": "Тип",       "id": "type",    "editable": True, "presentation": "dropdown"},
    {"name": "Цвет (hex)","id": "color",   "editable": True},
    {"name": "Ось Y",     "id": "yaxis",   "editable": True, "presentation": "dropdown"},
    {"name": "Видимость", "id": "visible", "editable": True, "presentation": "dropdown"},
]

TABLE_DROPDOWN = {
    "chart":   {"options": CHART_NUMS,    "clearable": False},
    "type":    {"options": LINE_TYPES,    "clearable": False},
    "yaxis":   {"options": Y_AXES,        "clearable": False},
    "visible": {"options": VISIBLE_OPTS,  "clearable": False},
}


_SIDEBAR_OPEN_W  = 260   # px, expanded
_SIDEBAR_CLOSED_W = 38   # px, collapsed — just enough for the toggle button


def _sidebar():
    """Fixed sidebar. Inner content is always 260 px; outer width is
    controlled by the callback (260 / 38 px) and clips via overflow:hidden.
    The toggle button sits at the far left so it stays visible when collapsed."""
    return html.Div(
        # ── Inner content (fixed width, never reflows) ─────────────────────
        html.Div(
            [
                # Header row: [◀▶ btn] [CSV ФАЙЛ label]
                # Button MUST be leftmost so it's visible in collapsed (38 px) state
                dbc.Row(
                    [
                        dbc.Col(
                            dbc.Button(
                                "◀",
                                id="btn-toggle-sidebar",
                                color="light",
                                size="sm",
                                n_clicks=0,
                                title="Свернуть / развернуть панель",
                                style={"padding": "2px 6px"},
                            ),
                            width="auto",
                            className="pe-2",
                        ),
                        dbc.Col(
                            html.H6(
                                "CSV ФАЙЛ",
                                className="text-muted fw-bold mb-0",
                                style={"fontSize": "11px"},
                            ),
                            width="auto",
                            className="align-self-center",
                        ),
                    ],
                    className="mb-1 align-items-center g-0",
                ),

                dbc.InputGroup(
                    [
                        dcc.Dropdown(
                            id="dd-file",
                            placeholder="Выберите файл...",
                            clearable=False,
                            style={"flex": 1, "minWidth": 0, "fontSize": "13px"},
                        ),
                        dbc.Button(
                            "↺", id="btn-refresh-files", n_clicks=0,
                            outline=True, color="secondary", size="sm",
                            title="Обновить список файлов",
                        ),
                    ],
                    className="mb-1",
                ),
                html.Div(id="file-info", className="text-muted mb-3", style={"fontSize": "12px"}),

                html.H6("ОСЬ X", className="text-muted fw-bold mb-1", style={"fontSize": "11px"}),
                dcc.Dropdown(
                    id="dd-xaxis",
                    placeholder="Индекс строки (по умолчанию)",
                    clearable=True,
                    className="mb-3",
                    style={"fontSize": "13px"},
                ),

                html.H6("СТОЛБЦЫ ДАННЫХ", className="text-muted fw-bold mb-1", style={"fontSize": "11px"}),
                dbc.Input(
                    id="input-col-search",
                    placeholder="Поиск по имени...",
                    size="sm",
                    className="mb-2",
                ),
                html.Div(
                    dcc.Checklist(
                        id="checklist-cols",
                        options=[],
                        value=[],
                        inputStyle={"marginRight": "6px"},
                        labelStyle={"display": "block", "fontSize": "13px", "marginBottom": "2px"},
                    ),
                    style={"overflowY": "auto", "maxHeight": "360px", "marginBottom": "10px"},
                ),
                dbc.ButtonGroup(
                    [
                        dbc.Button("Добавить", id="btn-add-cols", n_clicks=0,
                                   color="primary", size="sm", className="w-50"),
                        dbc.Button("Сбросить", id="btn-clear-selection", n_clicks=0,
                                   color="secondary", outline=True, size="sm", className="w-50"),
                    ],
                    className="w-100",
                ),
            ],
            style={
                "width": "260px",
                "minWidth": "260px",
                "padding": "10px 12px",
                "overflowY": "auto",
                "height": "100vh",
            },
        ),
        id="sidebar-panel",
        style={
            "position": "fixed",
            "left": 0,
            "top": 0,
            "height": "100vh",
            "width": "260px",
            "zIndex": 100,
            "borderRight": "1px solid #dee2e6",
            "background": "#f8f9fa",
        },
    )


def _config_panel():
    return html.Div(
        [
            # ── Header (always visible) ────────────────────────────────────
            dbc.Row(
                [
                    dbc.Col(html.H5("Назначение столбцов", className="mb-0"), width="auto"),
                    dbc.Col(
                        dbc.ButtonGroup([
                            dbc.Button(
                                "▲", id="btn-toggle-config", n_clicks=0,
                                color="secondary", outline=True, size="sm",
                                title="Свернуть / развернуть",
                            ),
                            dbc.Button(
                                "Очистить всё", id="btn-clear-all", n_clicks=0,
                                color="danger", outline=True, size="sm",
                            ),
                        ]),
                        width="auto",
                    ),
                ],
                className="mb-2 align-items-center justify-content-between g-0",
            ),
            # ── Collapsible body ───────────────────────────────────────────
            dbc.Collapse(
                id="collapse-config",
                is_open=True,
                children=[
                    html.Div(
                        id="table-hint",
                        children=html.P(
                            "Выберите файл и добавьте столбцы через боковую панель.",
                            className="text-muted",
                            style={"fontSize": "13px"},
                        ),
                    ),
                    dash_table.DataTable(
                        id="table-column-config",
                        columns=TABLE_COLUMNS,
                        dropdown=TABLE_DROPDOWN,
                        data=[],
                        row_deletable=True,
                        editable=True,
                        style_table={"overflowX": "auto"},
                        style_cell={
                            "padding": "4px 10px",
                            "fontSize": "13px",
                            "fontFamily": "inherit",
                            "whiteSpace": "normal",
                        },
                        style_header={
                            "fontWeight": "bold",
                            "backgroundColor": "#f1f3f5",
                            "fontSize": "12px",
                        },
                        style_data_conditional=[
                            {
                                "if": {"filter_query": '{visible} = "no"'},
                                "opacity": 0.45,
                                "fontStyle": "italic",
                            }
                        ],
                        page_action="none",
                    ),
                ],
            ),
        ],
        className="mb-3",
    )


def _charts_panel():
    return html.Div(
        [
            html.H5("Графики", className="mb-3"),
            html.Div(id="charts-container"),
        ]
    )


def create_layout():
    return html.Div(
        [
            # ── Stores ────────────────────────────────────────────────────────
            dcc.Store(id="store-selected-file"),
            dcc.Store(id="store-x-column"),
            dcc.Store(id="store-session-dummy"),
            dcc.Store(id="store-sidebar-open", data=True),

            # ── Session restore modal ─────────────────────────────────────────
            dbc.Modal(
                [
                    dbc.ModalHeader(dbc.ModalTitle("Восстановить сессию")),
                    dbc.ModalBody(
                        "Найдена сохранённая сессия. Хотите её восстановить?"
                    ),
                    dbc.ModalFooter(
                        [
                            dbc.Button(
                                "Восстановить", id="btn-restore-yes",
                                color="primary", className="me-2",
                            ),
                            dbc.Button(
                                "Начать заново", id="btn-restore-no",
                                color="secondary", outline=True,
                            ),
                        ]
                    ),
                ],
                id="modal-restore",
                is_open=False,
                backdrop="static",
            ),

            # ── One-shot init trigger ─────────────────────────────────────────
            dcc.Interval(
                id="interval-init", interval=400, n_intervals=0, max_intervals=1
            ),

            # ── Sidebar ───────────────────────────────────────────────────────
            _sidebar(),

            # ── Main area ─────────────────────────────────────────────────────
            html.Div(
                [_config_panel(), html.Hr(className="my-3"), _charts_panel()],
                id="main-content",
                style={"marginLeft": f"{_SIDEBAR_OPEN_W + 8}px", "padding": "20px 24px"},
            ),
        ]
    )
