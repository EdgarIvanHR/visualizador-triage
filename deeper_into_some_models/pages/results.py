import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from dash import html, dcc, callback, Input, Output, register_page
import json
import os
from modulos.table_generator.carga_de_datos import DataLoader as dl
from single_model_plotter import SingleModelGraphics as smg
from group_model_plotter import GroupModelGraphics as gmg


register_page(__name__, path="/results")

layout = html.Div([
    html.Div([
        dbc.Button("Volver al Menú", href="/", color="secondary", className="me-2"),
    ], className="mt-4 d-flex justify-content-center"),

    html.Div(id='graphics-output', className="mt-4")
])




# Paleta de colores personalizada
def color_from_index(index):
    base_colors = ["#8e44ad", "#2980b9", "#16a085", "#d35400", "#c0392b"]
    return base_colors[index % len(base_colors)]

# Esta es la función que puedes reemplazar por la tuya
def generar_grafica_personalizada(graphic_definition, expandido=False):
    experiment_hash = graphic_definition['experiment_hash']
    id_units_list = graphic_definition['units_input']
    graphic_type = graphic_definition['graphic_type']
    model_group_id = graphic_definition.get('model_group_id')
    model_id = graphic_definition.get('model_id')
    model_type = graphic_definition.get('model_type')
    extra_info = graphic_definition.get('extra_info', {})

    estilo = {
        "width": "100%" if expandido else "none",
        "height": "35%",
        "margin": "auto"
    }

    
    if graphic_type in ['scores','rayid','crosstabs','fimodel']:
        single_plotter = smg(model_id)
        if graphic_type == 'scores':
            fig = single_plotter.plot_scores_for_specific_model_over_specific_units(id_units_list, create_aux_table= False)
        elif graphic_type == 'rayid':
            fig = single_plotter.plot_rayid_curve(id_units_list)
        elif graphic_type == 'crosstabs':
            top_n = extra_info.get('top_n')
            fig = single_plotter.plot_crosstabs_for_specific_model_over_specific_units(
                id_units_list, rank_threshold=top_n , create_aux_table= False
            )
        elif graphic_type == 'fimodel':
            try:
                fig1, fig2 = single_plotter.plot_feature_importance()
                return html.Div([
                    dcc.Graph(figure=fig1, config={"responsive": True}, style=estilo),
                    dcc.Graph(figure=fig2, config={"responsive": True}, style=estilo)
                ])
            except Exception as e:
                return html.Div(f"Error al generar gráfico de fimodel: {str(e)}")

    # en caso de qurer visualizaciones diferentes dependiendo  de si es un modelo o un grupo de modelos
    if graphic_type in ['tiempos', 'tiempo_desde_inicio']:
        if model_type == 'model group':
            model_group_plotter = gmg(model_group_id)
            if graphic_type == 'tiempos':
                top_n = extra_info.get('top_n')
                # print(top_n)
                fig = model_group_plotter.plot_distribucion_tiempos_fin(id_units_list = id_units_list, top_k = top_n , create_aux_table= False)
            elif graphic_type == 'tiempo_desde_inicio':
                # print(top_n)
                top_n = extra_info.get('top_n')
                fig = model_group_plotter.plot_distribucion_tiempos_fin(id_units_list = id_units_list, top_k = top_n, create_aux_table= False)
        else:
            model_group_plotter = gmg(model_group_id)
            if graphic_type == 'tiempos':
                top_n = extra_info.get('top_n')
                fig = model_group_plotter.plot_distribucion_tiempos_fin(id_units_list, top_n , create_aux_table= False)
            elif graphic_type == 'tiempo_desde_inicio':
                top_n = extra_info.get('top_n')
                fig = model_group_plotter.plot_distribucion_tiempos_fin(id_units_list, top_n , create_aux_table= False)
                
    # Gráficos Exclusivos del Grupo de Modelos
    if graphic_type in ['fiunique','persistencia']:
        model_group_plotter = gmg(model_group_id)
        if graphic_type == 'persistencia':
            top_n = extra_info.get('top_n')
            fig = model_group_plotter.plot_persistencia_en_predicciones(id_units_list, top_n, create_aux_table= False)
        elif graphic_type == 'fiunique':
            fig = model_group_plotter.plot_feature_importance()
        else:
            return html.Div(f"Tipo de gráfico no reconocido para el tipo de gráfica: {graphic_type}")



    return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)
    




def guardar_app_data_en_archivo(data, filename="app_data_debug.txt"):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False))


@callback(
    Output('graphics-output', 'children'),
    Input('app-store', 'data'),
    prevent_initial_call=False
)
def mostrar_graficas(app_data):
    if not app_data:
        return html.Div("No hay datos para mostrar.")

    guardar_app_data_en_archivo(app_data)

    columnas = []
    num_columnas = len(app_data)
    col_width = max(12 // num_columnas, 3)
    modo_expandido = num_columnas == 1

    auxiliar_table_info = {"experiment_hash": None, "units_list": None}

    for col_idx, graf_list in enumerate(app_data):
        color = color_from_index(col_idx)
        graficas_renderizadas = []
        prev_tipo = None
        print("-------------INICIA LA COLUMNA {0} -------------".format(col_idx))
        for grafica in graf_list:
            tipo = grafica['graphic_type']
            model_id = grafica['model_id']
            model_group = grafica['model_group_id']
            model_type = grafica.get('model_type', '')
            units = grafica.get('units_input', [])
            extra_info = grafica.get('extra_info', {})
            experiment_hash = grafica.get('experiment_hash')

            print("El model_group_id es: {0} y el tipo de gráfica es : {1}".format(model_group, tipo))
            # Actualizar tabla auxiliar solo si cambió el experimento o las unidades
            if (
                experiment_hash != auxiliar_table_info['experiment_hash']
                or set(units) != set(auxiliar_table_info['units_list'] or [])
            ):
                data_loader = dl(experiment_hash)
                data_loader.create_auxiliar_table(units)
                print("CREANDO LA TABLA AUXILIAR con exp_hash = {0} y id_units = {1} ...................................................................".format(experiment_hash, units))
                auxiliar_table_info = {
                    'experiment_hash': experiment_hash,
                    'units_list': units
                }

            # Subtítulo
            subtitulo = tipo
            if tipo in ['crosstabs', 'persistencia', 'tiempos', 'tiempo_desde_inicio'] and 'top_n' in extra_info:
                subtitulo += f" (top_n={extra_info['top_n']})"

            grafico = generar_grafica_personalizada(grafica, expandido=modo_expandido)

            # Separador de tipo de gráfica si cambia
            if prev_tipo != tipo:
                graficas_renderizadas.append(html.Div([
                    html.Div(style={
                        "height": "4px",
                        "backgroundColor": color,
                        "opacity": "0.6",
                        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                        "margin": "0.75rem 0",
                        "borderRadius": "2px"
                    }),
                    html.H6(subtitulo, style={
                        "color": f"{color}AA",
                        "fontSize": "1.2rem",
                        "fontWeight": "bold"
                    })
                ]))
            graficas_renderizadas.append(grafico)
            prev_tipo = tipo

        # Encabezado de la columna
        encabezado = f"{model_group} | {', '.join(map(str, units))}"
        columna = dbc.Col(
            html.Div([
                html.H4(encabezado, style={
                    "color": color,
                    "fontSize": "1.6rem",
                    "fontWeight": "bold"
                }),
                *graficas_renderizadas
            ], style={
                "border": f"2px solid {color}",
                "borderRadius": "10px",
                "padding": "1rem"
            }),
            width=col_width,
        )
        columnas.append(columna)

    if num_columnas == 1:
        return html.Div(dbc.Row(columnas, className="g-4"))

    elif num_columnas == 2:
        return html.Div(dbc.Row(columnas, className="g-4"), style={"width": "100%"})

    else:
        return html.Div(
            dbc.Row(columnas, className="g-4", style={"flexWrap": "nowrap"}),
            style={
                "overflowX": "auto",
                "whiteSpace": "nowrap",
                "display": "flex",
                "gap": "1rem",
                "paddingBottom": "1rem"
            }
        )


