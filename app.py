import dash
import dash_bootstrap_components as dbc

from layout import create_layout
import callbacks  # noqa: F401  — registers all @callback decorators

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    title="CSV Charts",
)
app.layout = create_layout()

if __name__ == "__main__":
    import os
    # When DASH_NO_RELOAD=1 (VS Code debugger), disable hot-reload so the
    # debugger attaches to the correct process instead of the reloader stub.
    use_reloader = os.environ.get("DASH_NO_RELOAD") != "1"
    app.run(debug=True, host="127.0.0.1", port=8050, use_reloader=use_reloader)
