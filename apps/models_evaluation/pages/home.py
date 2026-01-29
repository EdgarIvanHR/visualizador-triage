# pages/home.py

from dash import html, dcc, Input, Output, State, ALL, callback, register_page, ctx, MATCH
import dash
import dash_bootstrap_components as dbc
from sqlalchemy import create_engine,  text, bindparam
import pandas as pd

from config.config_loader import CONFIG


register_page(__name__, path="/")


# Opciones según tipo
model_group_options = [
    # {'label': 'Información extra', 'value': 'info_extra'},  # <-- NUEVA LÍNEA
    {'label': 'Scores', 'value': 'scores'},
    {'label': 'Curvas de Rayid', 'value': 'rayid'},
    {'label': 'Feature Importance model by model', 'value': 'fimodel'},
    {'label': 'One graphic Feature Importance', 'value': 'fiunique'},
    {'label': 'Crosstabs', 'value': 'crosstabs'},
    # {'label': 'Persistencia', 'value': 'persistencia'},
    # {'label': 'Tiempos de finalización', 'value': 'tiempos'},
    # {'label': 'Tiempo desde que se iniciaron', 'value': 'tiempo_desde_inicio'},
]


single_model_options = [
    {'label': 'Scores', 'value': 'scores'},
    {'label': 'Curvas de Rayid', 'value': 'rayid'},
    {'label': 'Feature Importance model by model', 'value': 'fimodel'},
    # {'label': 'One graphic Feature Importance', 'value': 'fiunique'},
    {'label': 'Crosstabs', 'value': 'crosstabs'},
    {'label': 'Tiempos de finalización', 'value': 'tiempos'},
    {'label': 'Tiempo desde que se iniciaron', 'value': 'tiempo_desde_inicio'}  # <--- nueva opción
]

def get_model_group_from_model_id(model_id):
    '''
    '''
    query_model_group = text('''
    select model_group_id from triage_metadata.models m 
    where m.model_id = {0}
    limit 1;
    '''.format(model_id))
    
    engine = create_engine("postgresql+psycopg2://")
    with engine.begin() as conexion:
        model_group_id = pd.read_sql(query_model_group,conexion)['model_group_id'].iloc[0]
    return model_group_id

def get_models_from_model_group_id(model_group_id, experiment_hash):
    """
    """ 
    query_models = text('''
        select distinct model_id from  triage_metadata.models m 
        join triage_metadata.experiment_models as em
        on em.model_hash = m.model_hash
        where m.model_group_id = {0}
        and em.experiment_hash = '{1}';
    '''.format(model_group_id,experiment_hash))
    
    engine = create_engine("postgresql+psycopg2://")
    with engine.begin() as conexion:
        models_id = pd.read_sql(query_models,conexion)['model_id'].values
            
    return models_id

# def get_experiment_hash_for_model(ID, model_group = True):
#     '''
#         model_group = True implica que el ID es de el model_group_id. En otro caso, se asumirá que es del model_id
#     '''
    
#     if model_group:
#         column = "model_group_id"
#     else:
#         column = "model_id"
        
#     query_exp_hash_model = text('''
#         select experiment_hash from triage_metadata.experiment_models em 
#         join triage_metadata.models m 
#         on em.model_hash = m.model_hash 
#         where m.{0} = {0}
#         limit 1;
#     '''.format(column,ID))

#     engine = create_engine("postgresql+psycopg2://")
#     with engine.begin() as conexion:
#         experiment_hash = pd.read_sql(query_exp_hash_model,conexion)['experiment_hash'].iloc[0]
            
#     return experiment_hash


def build_experiment_block(index, values=None):
    if values is None:
        values = {}

    # Valores por defecto
    id_val = values.get('id-input', '')
    units_val = values.get('units-input', '')
    model_type_val = values.get('model-type-radio', 'model group')
    options_checklist_val = values.get('options-checklist', [])
    top_n_val = values.get('top-n', None)
    experiment_val = values.get('experiment-dropdown', '')

    # Opciones de ejemplo para el Dropdown (debes generar dinámicamente según el ID)
    experiment_options = CONFIG['experiment_app_menu_options']

    show_model_group = model_type_val == 'model group'
    show_single_model = model_type_val == 'single model'

    dynamic_options = []

    if show_model_group:
        dynamic_options.append(
            dbc.Checklist(
                id={'type': 'options-checklist', 'index': index},
                options=model_group_options,
                value=options_checklist_val,
                labelStyle={'display': 'block'},
                className='mb-2'
            )
        )
    elif show_single_model:
        dynamic_options.append(
            dbc.Checklist(
                id={'type': 'options-checklist', 'index': index},
                options=single_model_options,
                value=options_checklist_val,
                labelStyle={'display': 'block'},
                className='mb-2'
            )
        )

    if show_model_group or show_single_model:
        dynamic_options.append(
            html.Div([
                html.Div("Top N:", className="small fw-bold"),
                dcc.Input(
                    id={'type': 'top-n', 'index': index},
                    type='number',
                    placeholder='Top N de carpetas utilizado para crosstabs, persistencia y tiempos de finalización',
                    value=top_n_val,
                    className='form-control form-control-sm mb-2'
                )
            ])
        )

    return dbc.Card(
        dbc.CardBody([
            html.Hr(),
            html.H5(f"Configuración {index + 1}"),

            html.Div([
                html.Label("ID:", className="small"),
                dcc.Input(
                    id={'type': 'id-input', 'index': index},
                    type='number',
                    placeholder='Introduce el ID',
                    value=id_val,
                    className='form-control form-control-sm mb-2'
                )
            ]),

            html.Div([
                html.Label("Experimentos:", className="small"),
                dcc.Dropdown(
                    id={'type': 'experiment-dropdown', 'index': index},
                    options=experiment_options,
                    value=experiment_val,
                    multi=False,
                    placeholder="Selecciona el experimento",
                    className='mb-2'
                )
            ]),

            html.Div([
                html.Label("Unidades:", className="small"),
                dcc.Input(
                    id={'type': 'units-input', 'index': index},
                    type='text',
                    placeholder='ID de unidades separadas por comas',
                    value=units_val,
                    className='form-control form-control-sm mb-2'
                )
            ]),

            html.Div([
                html.Label("Tipo de modelo:", className="small"),
                dcc.RadioItems(
                    id={'type': 'model-type-radio', 'index': index},
                    options=[
                        {'label': 'Model Group', 'value': 'model group'},
                        {'label': 'Single Model', 'value': 'single model'}
                    ],
                    value=model_type_val,
                    labelStyle={'display': 'inline-block', 'margin-right': '15px'},
                    inputStyle={'margin-right': '5px'},
                    className='mb-3'
                )
            ]),

            html.Div(id={'type': 'dynamic-options', 'index': index}, children=dynamic_options)
        ]),
        className="mb-4 rounded shadow-sm p-3",
        style={'borderColor': '#a084ca', 'borderWidth': '6px', 'borderStyle': 'solid'}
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
    State({'type': 'id-input', 'index': ALL}, 'value'),
    State({'type': 'units-input', 'index': ALL}, 'value'),
    State({'type': 'model-type-radio', 'index': ALL}, 'value'),
    State({'type': 'options-checklist', 'index': ALL}, 'value'),
    State({'type': 'top-n', 'index': ALL}, 'value'),
    State({'type': 'experiment-dropdown', 'index': ALL}, 'value'),  # <- nuevo estado
    prevent_initial_call=True
)
def modify_experiment_blocks(n_clicks_add, n_clicks_remove, children,
                             id_list, units_list, model_type_list,
                             options_checklist_list, top_n_list, experiment_list):

    triggered_id = ctx.triggered_id

    def safe_get(lst, i, default=None):
        try:
            return lst[i]
        except IndexError:
            return default

    def build_all_blocks(num_blocks):
        blocks = []
        for i in range(num_blocks):
            values = {
                'id-input': safe_get(id_list, i, ''),
                'units-input': safe_get(units_list, i, ''),
                'model-type-radio': safe_get(model_type_list, i, 'model group'),
                'options-checklist': safe_get(options_checklist_list, i, []),
                'top-n': safe_get(top_n_list, i, None),
                'experiment-dropdown': safe_get(experiment_list, i, None)
            }
            blocks.append(build_experiment_block(i, values))
        return blocks

    if triggered_id == 'add-experiment-btn':
        new_children = build_all_blocks(len(children))
        last_index = len(children) - 1
        last_values = {
            'id-input': safe_get(id_list, last_index, ''),
            'units-input': safe_get(units_list, last_index, ''),
            'model-type-radio': safe_get(model_type_list, last_index, 'model group'),
            'options-checklist': safe_get(options_checklist_list, last_index, []),
            'top-n': safe_get(top_n_list, last_index, None),
            'experiment-dropdown': safe_get(experiment_list, last_index, None)
        }
        new_children.append(build_experiment_block(len(children), last_values))
        return new_children

    elif triggered_id == 'remove-experiment-btn':
        if len(children) > 1:
            return build_all_blocks(len(children) - 1)

    return children





@callback(
    Output({'type': 'dynamic-options', 'index': MATCH}, 'children'),
    Input({'type': 'model-type-radio', 'index': MATCH}, 'value'),
    State({'type': 'options-checklist', 'index': ALL}, 'value'),
    State({'type': 'top-n', 'index': ALL}, 'value'),
    State({'type': 'options-checklist', 'index': ALL}, 'id'),
    State({'type': 'top-n', 'index': ALL}, 'id'),
    State({'type': 'model-type-radio', 'index': MATCH}, 'id'),
)
def toggle_model_type_inputs(model_type_value, checklist_values, top_n_values,
                             checklist_ids, top_n_ids, radio_id):
    index = radio_id['index']

    # Recuperar valores actuales del bloque que se está modificando
    checklist_val = None
    for val, id_ in zip(checklist_values, checklist_ids):
        if id_['index'] == index:
            checklist_val = val
            break

    top_n_val = None
    for val, id_ in zip(top_n_values, top_n_ids):
        if id_['index'] == index:
            top_n_val = val
            break


    options = model_group_options if model_type_value == 'model group' else single_model_options

    return [
        dbc.Checklist(
            id={'type': 'options-checklist', 'index': index},
            options=options,
            value=checklist_val,
            labelStyle={'display': 'block'},
            className='mb-2'
        ),
        html.Div([
            html.Div("Top N:", className="small fw-bold"),
            dcc.Input(
                id={'type': 'top-n', 'index': index},
                type='number',
                placeholder='Top N de carpetas utilizado para crosstabs, persistencia y tiempos de finalización',
                value=top_n_val,
                className='form-control form-control-sm mb-2'
            )
        ])
    ]




@callback(
    Output('app-store', 'data'),
    Output('submit-btn', 'href'),
    Input('submit-btn', 'n_clicks'),
    State({'type': 'id-input', 'index': ALL}, 'value'),
    State({'type': 'units-input', 'index': ALL}, 'value'),
    State({'type': 'model-type-radio', 'index': ALL}, 'value'),
    State({'type': 'options-checklist', 'index': ALL}, 'value'),
    State({'type': 'top-n', 'index': ALL}, 'value'),
    State({'type': 'experiment-dropdown', 'index': ALL}, 'value'),
    prevent_initial_call=True
)
def update_store_and_set_href(n_clicks, id_list, units_list, model_type_list,
                              options_checklist_list, top_n_list, experiment_list):
    if not n_clicks:
        return dash.no_update, dash.no_update

    all_column_data = []

    def safe_get(lst, i, default=None):
        try:
            return lst[i]
        except (IndexError, TypeError):
            return default

    for i in range(len(id_list)):
        block_id = safe_get(id_list, i)
        model_type = safe_get(model_type_list, i, 'model group')
        selected_graphics = safe_get(options_checklist_list, i, [])
        top_n = safe_get(top_n_list, i)
        experiment_hash = safe_get(experiment_list, i)
        units_input = safe_get(units_list, i, '')
        # units_input = [int(u.strip()) for u in safe_get(units_list, i, '').split(',') if u.strip().isdigit()]

        column_graphs = []

        if model_type == 'model group':
            model_ids = get_models_from_model_group_id(block_id, experiment_hash)

            for graphic_type in selected_graphics:

                # Caso especial para info_extra (varios por categoría)
                if graphic_type == 'info_extra':
                    for cat_i in ['tipo_crimen', 'criterio_de_finaizacion', 'siguiente_unidad', 'Overlap', 'distribucion_tiempos_fin']:
                        column_graphs.append({
                            'graphic_type': graphic_type,
                            'model_group_id': block_id,
                            'model_id': None,
                            'experiment_hash': experiment_hash,
                            'units_input': units_input,
                            'extra_info': {'category': cat_i, 'top_n': top_n},
                            'model_type': 'model group'
                        })
                    continue  # No seguir procesando como gráfico normal

                # Caso especial para fiunique (dos gráficos)
                elif graphic_type == 'fiunique':
                    for agg_option in ['aggregated', 'no_aggregated']:
                        column_graphs.append({
                            'graphic_type': graphic_type,
                            'model_group_id': block_id,
                            'model_id': None,
                            'experiment_hash': experiment_hash,
                            'units_input': units_input,
                            'extra_info': {'agg': agg_option},
                            'model_type': 'model group'
                        })
                    continue  # Ya se agregó, no continuar

                # Otros gráficos únicos por model group
                elif graphic_type in ['persistencia', 'tiempos', 'tiempo_desde_inicio']:
                    extra_info = {}
                    if top_n is not None:
                        extra_info['top_n'] = top_n

                    column_graphs.append({
                        'graphic_type': graphic_type,
                        'model_group_id': block_id,
                        'model_id': None,
                        'experiment_hash': experiment_hash,
                        'units_input': units_input,
                        'extra_info': extra_info,
                        'model_type': 'model group'
                    })


                else:
                    # Gráficos por modelo dentro del grupo
                    for model_id in model_ids:
                        extra_info = {}
                        if graphic_type == 'crosstabs' or 'scores' and top_n is not None:
                            extra_info['top_n'] = top_n

                        column_graphs.append({
                            'graphic_type': graphic_type,
                            'model_id': model_id,
                            'model_group_id': block_id,
                            'experiment_hash': experiment_hash,
                            'units_input': units_input,
                            'extra_info': extra_info,
                            'model_type': 'model group'
                        })

        else:  # single model
            model_id = block_id
            model_group = get_model_group_from_model_id(model_id)
            for graphic_type in selected_graphics:
                extra_info = {}
                if graphic_type in ['crosstabs', 'persistencia', 'tiempos', 'tiempo_desde_inicio', 'scores'] and top_n is not None:
                    extra_info['top_n'] = top_n

                column_graphs.append({
                    'graphic_type': graphic_type,
                    'model_id': model_id,
                    'model_group_id': model_group,
                    'experiment_hash': experiment_hash,
                    'units_input': units_input,
                    'extra_info': extra_info,
                    'model_type': 'single model'
                })

        all_column_data.append(column_graphs)

    return all_column_data, "/results"




