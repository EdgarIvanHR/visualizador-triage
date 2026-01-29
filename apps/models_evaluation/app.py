from dash import html, dcc, Input, Output, State, ALL, callback, register_page, dash, Dash
import dash_bootstrap_components as dbc
import dash

app = Dash(
    __name__,
    use_pages=True,
    suppress_callback_exceptions=True,          # ← esto
    external_stylesheets=[dbc.themes.FLATLY],
    assets_folder='assets',
    assets_url_path='assets'
)

app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    dcc.Store(id='app-store'),
    dash.page_container
])


# Callback para añadir una fila eval-type / parameter / metric
# @callback(
#     Output('eval-list', 'children'),
#     Input('add-eval', 'n_clicks'),
#     State('eval-list', 'children'),
#     prevent_initial_call=True
# )
# def add_eval_row(n_clicks, existing_children):
#     new_index = len(existing_children)
#     new_row = dbc.Row([
#         dbc.Col(
#             dcc.Dropdown(
#                 id={'type': 'eval-type', 'index': new_index},
#                 options=[
#                     {'label': 'Accuracy', 'value': 'accuracy'},
#                     {'label': 'F1 Score', 'value': 'f1_score'},
#                     {'label': 'ROC AUC', 'value': 'roc_auc'},
#                 ],
#                 value='accuracy',
#                 clearable=False,
#                 placeholder="Tipo"
#             ), width=4
#         ),
#         dbc.Col(
#             dcc.Dropdown(
#                 id={'type': 'parameter', 'index': new_index},
#                 options=[
#                     {'label': 'Param A', 'value': 'A'},
#                     {'label': 'Param B', 'value': 'B'},
#                     {'label': 'Param C', 'value': 'C'},
#                 ],
#                 value='A',
#                 clearable=False,
#                 placeholder="Parámetro"
#             ), width=4
#         ),
#         dbc.Col(
#             dcc.Dropdown(
#                 id={'type': 'metric', 'index': new_index},
#                 options=[
#                     {'label': 'accuracy', 'value': 'accuracy'},
#                     {'label': 'precision', 'value': 'precision'},
#                     {'label': 'recall', 'value': 'recall'},
#                 ],
#                 value='accuracy',
#                 clearable=False,
#                 placeholder="Métrica"
#             ), width=4
#         ),
#     ], className="mb-3", id={'type': 'eval-row', 'index': new_index})
#     return existing_children + [new_row]

if __name__ == '__main__':
    import argparse
    import os

    parser = argparse.ArgumentParser(description="Run Dash app with a custom port")
    parser.add_argument("--port", type=int, default=os.getenv("PORT", 8051), help="Port number")
    args = parser.parse_args()

    app.run(debug=True, port=args.port)

