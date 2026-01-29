# pages/home.py

from dash import html, dcc, Input, Output, State, ALL, callback, register_page, ctx, MATCH
import dash
import dash_bootstrap_components as dbc
from config.config_loader import CONFIG

register_page(__name__, path="/")

def build_experiment_block(index, values=None):
    if values is None:
        values = {}

    # Valores por defecto
    experiment_val = values.get('experiment-dropdown', None)
    units_val = values.get('units-input', '')
    metric_val = values.get('metric-dropdown', None)
    parameter_val = values.get('parameter-input', '')
    graph_val = values.get('graph-checklist', ['evaluation'])
    threshold_val = values.get('threshold-input', None)
    max_from_best_val = values.get('max-from-best-input', None)

    # Valores para Rules
    rules_active = 'rules' in (graph_val or [])
    rules_top_n = values.get('rules-top-n', None)
    rules_best_avg_rw_weight1 = values.get('rules-best-avg-rw-weight1', None)
    rules_best_avg_rw_decay = values.get('rules-best-avg-rw-decay', None)
    rules_best_avg_value = values.get('rules-best-avg-value', False)
    rules_most_freq_best_dist = values.get('rules-most-freq-best-dist', False)
    rules_lowest_metric_var = values.get('rules-lowest-metric-var', False)

    audition_active = 'audition' in (graph_val or [])

    audition_fields = []
    if audition_active:
        audition_fields = dbc.Card(
            dbc.CardBody([
                html.H6("Audition", className="mb-3 fw-bold"),
    
                dbc.Row([
                    dbc.Col([
                        dbc.Label("Threshold:", className="small"),
                        dcc.Input(
                            id={'type': 'threshold-input', 'index': index},
                            type='number',
                            placeholder='Threshold',
                            value=threshold_val,
                            className='form-control form-control-sm',
                        ),
                    ], width=6),
                    dbc.Col([
                        dbc.Label("Max from best:", className="small"),
                        dcc.Input(
                            id={'type': 'max-from-best-input', 'index': index},
                            type='number',
                            placeholder='Max from best',
                            value=max_from_best_val,
                            className='form-control form-control-sm',
                        ),
                    ], width=6),
                ], className='mt-2')
            ]),
            className='mb-3 ps-3 border rounded',
            style={'backgroundColor': '#e6f4ea', 'borderColor': '#a084ca', 'borderWidth': '2px'}
        )


    # Campos Rules solo si está activo
    rules_fields = []
    if rules_active:
        rules_fields = dbc.Card(
            dbc.CardBody([
                html.H6("Rules", className="mb-3 fw-bold"),
    
                dbc.Row([
                    dbc.Col([
                        dbc.Label("Top N:", className="small"),
                        dcc.Input(
                            id={'type': 'rules-top-n', 'index': index},
                            type='number',
                            placeholder='Top N',
                            value=rules_top_n,
                            className='form-control form-control-sm',
                        ),
                    ], width=3),
                ], className="mb-2"),
    
                html.Div([
                    html.Div("Best average recency weighted", className="small fw-bold mb-1"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Weights:", className="small"),
                            dcc.Input(
                                id={'type': 'rules-best-avg-rw-weight1', 'index': index},
                                type='text',
                                placeholder='Weights separados por comas',
                                value=rules_best_avg_rw_weight1,
                                className='mb-2 w-100',
                                step=0.01,
                            ),
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Decay:", className="small"),
                            dcc.Input(
                                id={'type': 'rules-best-avg-rw-decay', 'index': index},
                                type='text',
                                placeholder='Decay, por ejemplo: linear',
                                value=rules_best_avg_rw_decay,
                                className='mb-2 w-100',
                                step=0.01,
                            ),
                        ], width=3),
                    ], className="mb-3")
                ], className="mb-2 ps-2"),
    
                dbc.Checklist(
                    options=[
                        {"label": "Best average value", "value": "best_avg_value"},
                        {"label": "Most frequent in best distance", "value": "most_freq_best_dist"},
                        {"label": "Lowest metric variance", "value": "lowest_metric_var"},
                    ],
                    value=[
                        k for k, v in [
                            ('best_avg_value', rules_best_avg_value),
                            ('most_freq_best_dist', rules_most_freq_best_dist),
                            ('lowest_metric_var', rules_lowest_metric_var)
                        ] if v
                    ],
                    id={'type': 'rules-checkboxes', 'index': index},
                    inline=False,
                    inputStyle={"margin-right": "10px"},
                )
            ]),
            className='mb-3 ps-3 border rounded',
            style={'backgroundColor': '#e8f1fb', 'borderColor': '#a084ca', 'borderWidth': '2px'}
        )


    return dbc.Card(
        dbc.CardBody([
            html.Hr(),
            html.H5(f"Configuración de experimento {index + 1}"),
    
            html.H6("Experimentos:"),
            dcc.Dropdown(
                id={'type': 'experiment-dropdown', 'index': index},
                # options=[
                #     {"label": "6 meses", "value": "5f2b752fb3c432a45115abb4614bc081"},
                #     {"label": "4 meses", "value": "f36d19a0f80ea6981eb36f92193a0ec1"},
                #     {"label": "3 meses", "value": "620cc2c079849421afe3e5ea18bef096"},
                #     {"label": "6 meses modelos entrenados solo en UID", "value": "9ade8a49632267906088974560c7d633"}
                # ],
                options = CONFIG['experiment_app_menu_options'],
                value=experiment_val,
                multi=False,
                placeholder="Selecciona el experimentos"
            ),
    
            html.H6("Subconjuntos a Evaluar (dejar vacío el campo si no hay):"),
            dcc.Input(
                id={'type': 'units-input', 'index': index},
                type='text',
                placeholder='Introduce el nombre del subconjunto que usaste en el archivo de configuración de Triage',
                value=units_val,
                className='mb-2 w-100'
            ),
    
            html.H6("Parámetro:"),
            dcc.Input(
                id={'type': 'parameter-input', 'index': index},
                type='text',
                placeholder='Introduce el parámetro',
                value=parameter_val,
                className='mb-2 w-100'
            ),
    
            html.H6("Métrica:"),
            dcc.Dropdown(
                id={'type': 'metric-dropdown', 'index': index},
                options=[
                    {'label': 'recall', 'value': 'recall'},
                    {'label': 'precision', 'value': 'precision'},
                ],
                value=metric_val,
                placeholder='Selecciona la métrica',
                className='mb-4 w-100'
            ),
    
            html.H6("Tipo de gráfica:"),
            dcc.Checklist(
                id={'type': 'graph-checklist', 'index': index},
                options=[
                    {'label': 'Evaluación', 'value': 'evaluation'},
                    {'label': 'Audition', 'value': 'audition'},
                    {'label': 'Tamaño de la cohorte y etiquetas positivas', 'value': 'evaluation_size'},
                    {'label': 'Rules', 'value': 'rules'},
                ],
                value=graph_val,
                className='mb-2',
                labelStyle={'display': 'block'}
            ),
    
            html.Div(id={'type': 'audition-fields', 'index': index}, children=audition_fields, className="mb-3"),
            html.Div(id={'type': 'rules-fields', 'index': index}, children=rules_fields),
        ]),
        className="mb-4 rounded shadow-sm p-3",
        style={
            'borderColor': '#a084ca',
            'borderWidth': '6px',
            'borderStyle': 'solid'
        }
    )





layout = dbc.Container([
    dbc.Card([
        dbc.CardBody([

            html.H4("Selecciona las visualizaciones", className="mb-4"),

            html.Div(id='experiments-container', children=[
                build_experiment_block(index=0)
            ]),

            dbc.Row([
                dbc.Col(dbc.Button(
                    "Añadir otro experimento",
                    id='add-experiment-btn',
                    color='info',
                    className='mb-4 w-100'
                ), width=6),
                dbc.Col(dbc.Button(
                    "Eliminar último experimento",
                    id='remove-experiment-btn',
                    color='danger',
                    className='mb-4 w-100'
                ), width=6),
            ]),

            dbc.Button(
                "Mostrar Gráficas",
                id='submit-btn',
                color='primary',
                className='mt-3 w-100',
                n_clicks=0
            )
        ])
    ], className="mt-4 shadow")
])


@callback(
    Output('experiments-container', 'children'),
    Input('add-experiment-btn', 'n_clicks'),
    Input('remove-experiment-btn', 'n_clicks'),
    State('experiments-container', 'children'),
    State({'type': 'experiment-dropdown', 'index': ALL}, 'value'),
    State({'type': 'units-input', 'index': ALL}, 'value'),
    State({'type': 'parameter-input', 'index': ALL}, 'value'),
    State({'type': 'metric-dropdown', 'index': ALL}, 'value'),
    State({'type': 'graph-checklist', 'index': ALL}, 'value'),
    State({'type': 'threshold-input', 'index': ALL}, 'value'),
    State({'type': 'max-from-best-input', 'index': ALL}, 'value'),
    State({'type': 'rules-top-n', 'index': ALL}, 'value'),
    State({'type': 'rules-best-avg-rw-weight1', 'index': ALL}, 'value'),
    State({'type': 'rules-best-avg-rw-decay', 'index': ALL}, 'value'),
    State({'type': 'rules-checkboxes', 'index': ALL}, 'value'),
    prevent_initial_call=True
)
def modify_experiment_blocks(n_clicks_add, n_clicks_remove, children,
                             exp_list, units_list, param_list, metric_list, graph_list,
                             threshold_list, max_from_best_list,
                             rules_top_n_list,
                             rules_rw_w1_list,
                             rules_rw_decay_list,
                             rules_checkboxes_list):

    triggered_id = ctx.triggered_id
    # import json

    # def debug_to_file(data, filename="debug_rules_values.txt"):
    #     with open(filename, "w", encoding="utf-8") as f:
    #         f.write(json.dumps(data, indent=2, ensure_ascii=False))

    # debug_data = {
    #     "rules_best_avg_rw_weight1_list": rules_rw_w1_list,
    #     "rules_best_avg_rw_decay_list": rules_rw_decay_list,
    #     "rules_checkboxes_list": rules_checkboxes_list,
    #     "rules_top_n_list": rules_top_n_list,
    # }
    # debug_to_file(debug_data)


    def safe_get(lst, i, default=None):
        try:
            return lst[i]
        except IndexError:
            return default

    def parse_bool(value):
        # Puede venir True, False, None o string
        if isinstance(value, bool):
            return value
        if value in [None, '', 'False', 'false', 0, '0']:
            return False
        return True

    def get_rules_values(i):
        vals = {}
        vals['rules-top-n'] = safe_get(rules_top_n_list, i, None)
        vals['rules-best-avg-rw-weight1'] = safe_get(rules_rw_w1_list, i, None)
        vals['rules-best-avg-rw-decay'] = safe_get(rules_rw_decay_list, i, None)

        # rules-checkboxes es lista de strings con los checkboxes marcados
        cb_values = safe_get(rules_checkboxes_list, i, [])
        if cb_values is None:
            cb_values = []

        # Booleans individuales que espera build_experiment_block
        vals['rules-best-avg-value'] = 'best_avg_value' in cb_values
        vals['rules-most-freq-best-dist'] = 'most_freq_best_dist' in cb_values
        vals['rules-lowest-metric-var'] = 'lowest_metric_var' in cb_values

        return vals

    def build_all_blocks(num_blocks):
        blocks = []
        for i in range(num_blocks):
            values = {
                'experiment-dropdown': safe_get(exp_list, i, None),
                'units-input': safe_get(units_list, i, ''),
                'parameter-input': safe_get(param_list, i, ''),
                'metric-dropdown': safe_get(metric_list, i, None),
                'graph-checklist': safe_get(graph_list, i, ['evaluation']),
                'threshold-input': safe_get(threshold_list, i, None),
                'max-from-best-input': safe_get(max_from_best_list, i, None),
            }
            values.update(get_rules_values(i))
            blocks.append(build_experiment_block(i, values))
        return blocks

    if triggered_id == 'add-experiment-btn':
        # Construir bloques actuales
        new_children = build_all_blocks(len(children))
        # Copiar último bloque para nuevo
        last_index = len(children) - 1
        last_values = {
            'experiment-dropdown': safe_get(exp_list, last_index, None),
            'units-input': safe_get(units_list, last_index, ''),
            'parameter-input': safe_get(param_list, last_index, ''),
            'metric-dropdown': safe_get(metric_list, last_index, None),
            'graph-checklist': safe_get(graph_list, last_index, ['evaluation']),
            'threshold-input': safe_get(threshold_list, last_index, None),
            'max-from-best-input': safe_get(max_from_best_list, last_index, None),
        }
        last_values.update(get_rules_values(last_index))
        new_children.append(build_experiment_block(len(children), last_values))
        return new_children

    elif triggered_id == 'remove-experiment-btn':
        if len(children) > 1:
            return build_all_blocks(len(children) - 1)

    # Si no hay acción, devolver igual
    return children





@callback(
    Output({'type': 'audition-fields', 'index': MATCH}, 'children'),
    Input({'type': 'graph-checklist', 'index': MATCH}, 'value'),
    State({'type': 'threshold-input', 'index': ALL}, 'value'),
    State({'type': 'max-from-best-input', 'index': ALL}, 'value'),
    State({'type': 'threshold-input', 'index': ALL}, 'id'),
    State({'type': 'max-from-best-input', 'index': ALL}, 'id'),
    State({'type': 'graph-checklist', 'index': MATCH}, 'id'),
)
def toggle_audition_inputs(graph_values, threshold_values, max_from_best_values,
                           threshold_ids, max_from_best_ids, graph_id):
    index = graph_id['index']

    threshold_val = None
    for val, id_ in zip(threshold_values, threshold_ids):
        if id_['index'] == index:
            threshold_val = val
            break

    max_from_best_val = None
    for val, id_ in zip(max_from_best_values, max_from_best_ids):
        if id_['index'] == index:
            max_from_best_val = val
            break

    if 'audition' in graph_values:
        return dbc.Card(
            dbc.CardBody([
                html.H6("Audition", className="mb-3 fw-bold"),
                dbc.Row([
                    dbc.Col([
                        dbc.Label("Threshold:", className="small"),
                        dcc.Input(
                            id={'type': 'threshold-input', 'index': index},
                            type='number',
                            placeholder='Threshold',
                            value=threshold_val,
                            className='form-control form-control-sm',
                        ),
                    ], width=6),
                    dbc.Col([
                        dbc.Label("Max from best:", className="small"),
                        dcc.Input(
                            id={'type': 'max-from-best-input', 'index': index},
                            type='number',
                            placeholder='Max from best',
                            value=max_from_best_val,
                            className='form-control form-control-sm',
                        ),
                    ], width=6),
                ], className='mt-2')
            ]),
            className='mb-3 ps-3 border rounded',
            style={'backgroundColor': '#e6f4ea', 'borderColor': '#a084ca', 'borderWidth': '2px'}
        )

    return []


@callback(
    Output({'type': 'rules-fields', 'index': MATCH}, 'children'),
    Input({'type': 'graph-checklist', 'index': MATCH}, 'value'),
    State({'type': 'rules-top-n', 'index': ALL}, 'value'),
    State({'type': 'rules-best-avg-rw-weight1', 'index': ALL}, 'value'),
    State({'type': 'rules-best-avg-rw-decay', 'index': ALL}, 'value'),
    State({'type': 'rules-checkboxes', 'index': ALL}, 'value'),
    State({'type': 'rules-fields', 'index': MATCH}, 'children'),
    State({'type': 'graph-checklist', 'index': MATCH}, 'id'),
)
def toggle_rules_fields(graph_values,
                        top_n_list, weight_list, decay_list, checkboxes_list,
                        current_children, graph_id):
    index = graph_id['index']

    if 'rules' in graph_values:

        def get_val(lst):
            for i, val in enumerate(lst):
                if i == index:
                    return val
            return None

        rules_top_n = get_val(top_n_list)
        rules_weight = get_val(weight_list)
        rules_decay = get_val(decay_list)
        rules_checkboxes = get_val(checkboxes_list) or []

        best_avg_value = 'best_avg_value' in rules_checkboxes
        most_freq_best_dist = 'most_freq_best_dist' in rules_checkboxes
        lowest_metric_var = 'lowest_metric_var' in rules_checkboxes

        rules_fields = dbc.Card(
            dbc.CardBody([
                html.H6("Rules", className="mb-3 fw-bold"),
                dbc.Row([
                    dbc.Col([
                        dbc.Label("Top N:", className="small"),
                        dcc.Input(
                            id={'type': 'rules-top-n', 'index': index},
                            type='number',
                            placeholder='Top N',
                            value=rules_top_n,
                            className='form-control form-control-sm',
                        ),
                    ], width=3),
                ], className="mb-3"),

                html.Div([
                    html.Small("Best average recency weighted", className="text-muted"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Weights:", className="small"),
                            dcc.Input(
                                id={'type': 'rules-best-avg-rw-weight1', 'index': index},
                                type='text',
                                placeholder='Weights separados por comas',
                                value=rules_weight,
                                className='mb-2 w-100',
                                step=0.01,
                            ),
                        ], width=4),
                        dbc.Col([
                            dbc.Label("Decay:", className="small"),
                            dcc.Input(
                                id={'type': 'rules-best-avg-rw-decay', 'index': index},
                                type='text',
                                placeholder='Decay, por ejemplo: linear',
                                value=rules_decay,
                                className='mb-2 w-100',
                                step=0.01,
                            ),
                        ], width=4),
                    ], className="mb-3 ps-3"),
                ], className="mb-2"),

                dbc.Row([
                    dbc.Col([
                        dbc.Checklist(
                            options=[
                                {"label": "Best average value", "value": "best_avg_value"},
                                {"label": "Most frequent in best distance", "value": "most_freq_best_dist"},
                                {"label": "Lowest metric variance", "value": "lowest_metric_var"},
                            ],
                            value=[
                                opt for opt, present in {
                                    'best_avg_value': best_avg_value,
                                    'most_freq_best_dist': most_freq_best_dist,
                                    'lowest_metric_var': lowest_metric_var,
                                }.items() if present
                            ],
                            id={'type': 'rules-checkboxes', 'index': index},
                            inline=False,
                            inputStyle={"margin-right": "10px"},
                        )
                    ], width=8),
                ])
            ]),
            className='mb-3 ps-3 border rounded',
            style={'backgroundColor': '#e8f1fb', 'borderColor': '#a084ca', 'borderWidth': '2px'}
        )
        return rules_fields

    return []




@callback(
    Output('app-store', 'data'),
    Output('submit-btn', 'href'),
    Input('submit-btn', 'n_clicks'),
    State({'type': 'experiment-dropdown', 'index': ALL}, 'value'),
    State({'type': 'units-input', 'index': ALL}, 'value'),
    State({'type': 'metric-dropdown', 'index': ALL}, 'value'),
    State({'type': 'parameter-input', 'index': ALL}, 'value'),
    State({'type': 'graph-checklist', 'index': ALL}, 'value'),
    State({'type': 'threshold-input', 'index': ALL}, 'value'),
    State({'type': 'max-from-best-input', 'index': ALL}, 'value'),
    State({'type': 'rules-top-n', 'index': ALL}, 'value'),
    State({'type': 'rules-best-avg-rw-weight1', 'index': ALL}, 'value'),
    State({'type': 'rules-best-avg-rw-decay', 'index': ALL}, 'value'),
    State({'type': 'rules-checkboxes', 'index': ALL}, 'value'),
    prevent_initial_call=True
)
def update_store_and_set_href(
    n_clicks,
    experiment_list,
    units_list,
    metric_list,
    parameter_list,
    graph_list,
    threshold_list,
    max_from_best_list,
    rules_top_n_list,
    rules_rw_weight1_list,
    rules_rw_decay_list,
    rules_checkboxes_list
):
    if not n_clicks:
        return dash.no_update, dash.no_update

    all_experiment_data = []

    def safe_get(lst, i, default=None):
        try:
            return lst[i]
        except (IndexError, TypeError):
            return default

    for i in range(len(experiment_list)):
        block_data = {
            'experiments': experiment_list[i],
            'units_input': units_list[i],
            'metric_input': metric_list[i],
            'parameter_input': parameter_list[i],
            'graph_type': {
                'evaluation': 'evaluation' in graph_list[i],
                'audition': 'audition' in graph_list[i],
                'evaluation_size': 'evaluation_size' in graph_list[i],
                'rules': 'rules' in graph_list[i]
            }
        }

        if 'audition' in graph_list[i]:
            block_data['threshold_input'] = safe_get(threshold_list, i)
            block_data['max_from_best_input'] = safe_get(max_from_best_list, i)

        # Añadir reglas si están activadas
        if 'rules-top-n' in block_data or \
           safe_get(rules_top_n_list, i) is not None or \
           safe_get(rules_rw_weight1_list, i) is not None or \
           safe_get(rules_rw_decay_list, i) is not None or \
           safe_get(rules_checkboxes_list, i) is not None:

            block_data['rules'] = {
                'top_n': safe_get(rules_top_n_list, i),
                'best_avg_rw': {
                    'weight1': [float(weight) for weight in safe_get(rules_rw_weight1_list, i).split(',')] ,
                    'decay': safe_get(rules_rw_decay_list, i)
                },
                'best_avg_value': False,
                'most_freq_best_dist': False,
                'lowest_metric_var': False
            }

            cb_values = safe_get(rules_checkboxes_list, i) or []
            if isinstance(cb_values, list):
                block_data['rules']['best_avg_value'] = 'best_avg_value' in cb_values
                block_data['rules']['most_freq_best_dist'] = 'most_freq_best_dist' in cb_values
                block_data['rules']['lowest_metric_var'] = 'lowest_metric_var' in cb_values

        all_experiment_data.append(block_data)

    return all_experiment_data, "/results"

