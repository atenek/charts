from dash import dcc, html
import dash_bootstrap_components as dbc

LINE_TYPES = [
    {"label": "Линия",   "value": "line"},
    {"label": "Столбцы", "value": "bar"},
    {"label": "Точки",   "value": "scatter"},
    {"label": "Область", "value": "area"},
]

Y_AXES = [
    {"label": "Левая",  "value": "left"},
    {"label": "Правая", "value": "right"},
]

# Columns and dropdown config for per-chart settings DataTable
CHART_COL_COLUMNS = [
    {"name": "Столбец",   "id": "col",   "editable": False},
    {"name": "Тип",       "id": "type",  "editable": True, "presentation": "dropdown"},
    {"name": "Цвет (hex)","id": "color", "editable": True},
    {"name": "Ось Y",     "id": "yaxis", "editable": True, "presentation": "dropdown"},
]

CHART_COL_DROPDOWN = {
    "type":  {"options": LINE_TYPES, "clearable": False},
    "yaxis": {"options": Y_AXES,     "clearable": False},
}


def _sidebar():
    return html.Div(
        [
            html.H6("CSV ФАЙЛ", className="text-muted fw-bold mb-1", style={"fontSize": "11px"}),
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
            html.Div(id="file-info", className="text-muted mb-4", style={"fontSize": "12px"}),

            html.H6("ОСЬ X", className="text-muted fw-bold mb-1", style={"fontSize": "11px"}),
            dcc.Dropdown(
                id="dd-xaxis",
                placeholder="Индекс строки (по умолчанию)",
                clearable=True,
                className="mb-4",
                style={"fontSize": "13px"},
            ),

            html.Hr(className="my-2"),
            html.P(
                "Загрузите CSV файл, затем выбирайте столбцы на каждом графике.",
                className="text-muted",
                style={"fontSize": "12px"},
            ),
        ],
        style={
            "width": "250px",
            "minWidth": "250px",
            "padding": "16px",
            "borderRight": "1px solid #dee2e6",
            "height": "100vh",
            "overflowY": "auto",
            "position": "fixed",
            "left": 0,
            "top": 0,
            "background": "#f8f9fa",
            "zIndex": 100,
        },
    )


def create_layout():
    return html.Div(
        [
            # ── Stores ────────────────────────────────────────────────────────
            dcc.Store(id="store-selected-file"),
            dcc.Store(id="store-x-column"),
            dcc.Store(
                id="store-charts",
                data=[{"id": 1, "title": "График 1", "cols": []}],
            ),
            dcc.Store(id="store-session-dummy"),

            # ── Session restore modal ─────────────────────────────────────────
            dbc.Modal(
                [
                    dbc.ModalHeader(dbc.ModalTitle("Восстановить сессию")),
                    dbc.ModalBody("Найдена сохранённая сессия. Хотите её восстановить?"),
                    dbc.ModalFooter(
                        [
                            dbc.Button("Восстановить", id="btn-restore-yes",
                                       color="primary", className="me-2"),
                            dbc.Button("Начать заново", id="btn-restore-no",
                                       color="secondary", outline=True),
                        ]
                    ),
                ],
                id="modal-restore",
                is_open=False,
                backdrop="static",
            ),

            # ── One-shot init trigger ─────────────────────────────────────────
            dcc.Interval(id="interval-init", interval=400, n_intervals=0, max_intervals=1),

            # ── Sidebar ───────────────────────────────────────────────────────
            _sidebar(),

            # ── Main area ─────────────────────────────────────────────────────
            html.Div(
                [
                    dbc.Button(
                        "+ Новый график",
                        id="btn-add-chart",
                        n_clicks=0,
                        color="success",
                        outline=True,
                        size="sm",
                        className="mb-3",
                    ),
                    html.Div(id="charts-container"),
                ],
                style={"marginLeft": "266px", "padding": "20px 24px"},
            ),
        ]
    )
