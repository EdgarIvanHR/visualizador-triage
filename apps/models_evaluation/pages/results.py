import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from dash import html, dcc, callback, Input, Output, register_page
import json
import os
from modulos.table_generator.carga_de_datos import DataLoader as dl
from modulos.table_generator.carga_de_datos import DataLoader as dl
from modulos.models_evaluation_graphics.single_model_plotter import SingleModelGraphics as smg
from modulos.models_evaluation_graphics.group_model_plotter import GroupModelGraphics as gmg
from modulos.models_evaluation_graphics.extra_info import ModelGroupsExtraInfo as mge
from config.config_loader import CONFIG

def from_unit_name_to_list(unit_name):
    unit_list =[]
    if unit_name == 'uid':
        unit_list = [32]
    elif unit_name == 'mat':
        unit_list = [64]
    elif unit_name == 'mat_uid':
        unit_list = [32,64]
    return unit_list

register_page(__name__, path="/results")

layout = html.Div([
    html.Div([
        dbc.Button("Volver al Menú", href="/", color="secondary", className="me-2"),
    ], className="mt-4 d-flex justify-content-center"),

    html.Div(id='graphics-output', className="mt-4")
])


def get_model_groups(app_data):
    '''
    Extrae todos los model_group_id únicos de una lista doblemente anidada.
    '''
    model_groups_id = set()
    for column in app_data:          # Cada columna es una lista de diccionarios
        for row in column:           # Cada row es un diccionario con 'model_group_id'
            model_groups_id.add(row['model_group_id'])
    return list(model_groups_id)


# Paleta de colores personalizada
def color_from_index(index):
    base_colors = ["#8e44ad", "#2980b9", "#16a085", "#d35400", "#c0392b"]
    return base_colors[index % len(base_colors)]

# Esta es la función que puedes reemplazar por la tuya
def generar_grafica_personalizada(graphic_definition, expandido=False, plotter_for_extra_info =  None):
    experiment_hash = graphic_definition['experiment_hash']
    id_units_list = graphic_definition['units_input']
    graphic_type = graphic_definition['graphic_type']
    model_group_id = graphic_definition.get('model_group_id')
    model_id = graphic_definition.get('model_id')
    model_type = graphic_definition.get('model_type')
    extra_info = graphic_definition.get('extra_info', {})

    # Altura fija para todos los gráficos
    altura_fija = "650px"
    estilo = {
        "width": "100%" if expandido else "none",
        "height": altura_fija,
        "margin": "auto"
    }

    try:
        if graphic_type in ['scores','rayid','crosstabs','fimodel']:
            single_plotter = smg(model_id)
            if graphic_type == 'scores':
                fig = single_plotter.plot_scores_for_specific_model_over_specific_units(extra_info['top_n'])
                return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

            elif graphic_type == 'rayid':
                fig = single_plotter.plot_rayid_curve(subset_name = id_units_list)
                return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

            elif graphic_type == 'crosstabs':
                top_n = extra_info.get('top_n')
                fig = single_plotter.plot_crosstabs_for_specific_model_over_specific_units( rank_threshold=top_n )
                return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

            elif graphic_type == 'fimodel':
                fig1, fig2 = single_plotter.plot_feature_importance()
                return html.Div([
                    dcc.Graph(figure=fig1, config={"responsive": True}, style=estilo),
                    dcc.Graph(figure=fig2, config={"responsive": True}, style=estilo)
                ], style={"display": "flex", "flexDirection": "column", "gap": "1rem"})

        # Visualizaciones según tipo de modelo
        if graphic_type in ['tiempos', 'tiempo_desde_inicio']:
            model_group_plotter = gmg(model_group_id)
            top_n = extra_info.get('top_n')

            if model_type == 'model group':
                if graphic_type == 'tiempos':
                    print("Estamos aquí en el IF<<<<---")
                    fig = model_group_plotter.plot_distribucion_tiempos_fin(id_units_list=from_unit_name_to_list(id_units_list), top_k=top_n, 
                                                                            create_aux_table=False)
                elif graphic_type == 'tiempo_desde_inicio':
                    fig = model_group_plotter.plot_distribucion_tiempos_existiendo(id_units_list=from_unit_name_to_list(id_units_list), top_k=top_n, 
                                                                                   create_aux_table=False)
            else:
                if graphic_type == 'tiempos':
                    fig = model_group_plotter.plot_distribucion_tiempos_fin(id_units_list, top_n, create_aux_table=False)
                elif graphic_type == 'tiempo_desde_inicio':
                    fig = model_group_plotter.plot_distribucion_tiempos_existiendo(id_units_list, top_n, create_aux_table=False)

            return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

        # Gráficos exclusivos de grupo de modelos
        if graphic_type in ['fiunique','persistencia','info_extra']:
            model_group_plotter = gmg(model_group_id)
            if graphic_type == 'persistencia':
                top_n = extra_info.get('top_n')
                fig = model_group_plotter.plot_persistencia_en_predicciones(from_unit_name_to_list(id_units_list), top_n, create_aux_table=False)
            elif graphic_type == 'info_extra':
                categoria = extra_info.get('category')
                if categoria == 'Overlap':
                    fig = plotter_for_extra_info.graficar_overlap()[model_group_id]
                elif categoria == 'distribucion_tiempos_fin':
                    fig = plotter_for_extra_info.graficar_cantidad_menores_unificado()
                else:
                    fig = plotter_for_extra_info.graficar_distribution(categoria = categoria)[model_group_id]
            elif graphic_type == 'fiunique':
                agg = extra_info.get('agg')
                fig1, fig2 = model_group_plotter.plot_feature_importance()
                if agg == 'aggregated':
                    fig = fig2
                else:
                    fig = fig1
            else:
                return html.Div(f"Tipo de gráfico no reconocido para el tipo de gráfica: {graphic_type}",
                                style={"height": altura_fija, "display": "flex", "alignItems": "center", "justifyContent": "center"})

            return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

        # Si no coincide ningún tipo
        return html.Div(f"Tipo de gráfico no reconocido: {graphic_type}",
                        style={"height": altura_fija, "display": "flex", "alignItems": "center", "justifyContent": "center"})

    except Exception as e:
        return html.Div(f"Error al generar gráfico: {str(e)}",
                        style={"height": altura_fija, "display": "flex", "alignItems": "center", "justifyContent": "center"})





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


    #### Esto es un pache, de momento la información extra se calcula aquí
    # model_group_id_list = get_model_groups(app_data)
    
    # topk = None
    # exists_info_extra = False
    # for graf in app_data:
    #     for grafica in graf:
    #         top_n_val = grafica.get('extra_info', {}).get('top_n')
    #         if top_n_val is not None:
    #             topk = top_n_val
    #             break
    #     if topk is not None:
    #         break

    # exists_info_extra = False
    # for graf in app_data:
    #     for grafica in graf:
    #         if  grafica.get('graphic_type', {}) == 'info_extra':
    #             exists_info_extra = True
    #             break
    #     if exists_info_extra:
    #         break
            
    # lista_de_unidades = from_unit_name_to_list(app_data[0][0].get('units_input', []))
    # print(f"LISTA DE UNIDADES : {lista_de_unidades}")

    # if exists_info_extra and topk:
    #     extra_info_plotter = mge(id_units_list = lista_de_unidades, model_group_id_list =  model_group_id_list, top_k = topk)
    # else:
    #     extra_info_plotter = None
    extra_info_plotter = None
    

    ###

    columnas = []
    num_columnas = len(app_data)
    modo_expandido = num_columnas == 1
    auxiliar_table_info = {"model_group_id": None, "units_list": None}
    # ancho_columna = "100%" if num_columnas == 1 else "1200px"
    width_config = CONFIG.get('width', None)  # valor opcional del config
    if modo_expandido:
        col_width = 12 # toda la pantalla
    elif width_config is not None:
        col_width = width_config # lo que el usuario haya especificado
    else:
        col_width = max(12 // num_experimentos, 3)  #  por defecto

    
    for col_idx, graf_list in enumerate(app_data):
        color = color_from_index(col_idx)
        graficas_renderizadas = []
        prev_tipo = None

        for grafica in graf_list:
            tipo = grafica['graphic_type']
            model_group = grafica['model_group_id']
            units = grafica.get('units_input', [])
            lista_de_unidades = from_unit_name_to_list(units)
            extra_info = grafica.get('extra_info', {})
            experiment_hash = grafica.get('experiment_hash')

            # Cargar tabla auxiliar solo si cambió
            # if (
            #     model_group != auxiliar_table_info['model_group_id']
            #     or set(lista_de_unidades) != set(auxiliar_table_info['units_list'] or [])
            # ):
            #     data_loader = dl(experiment_hash)
            #     data_loader.create_auxiliar_table(lista_de_unidades, [model_group])
            #     auxiliar_table_info = {
            #         'model_group_id': model_group,
            #         'units_list': lista_de_unidades
            #     }

            subtitulo = tipo
            if extra_info.get('category', []):
                subtitulo += f" - {extra_info.get('category', [])}"

            if tipo == 'fiunique':
                subtitulo = 'FI a lo largo del tiempo. Verión agregada y desagregada'
                
            if tipo in ['crosstabs', 'persistencia', 'tiempos', 'tiempo_desde_inicio'] and 'top_n' in extra_info:
                subtitulo += f" (top_n={extra_info['top_n']})"
            print("Estamos aquí en el FOR<<<<---")
            grafico = generar_grafica_personalizada(grafica, expandido=modo_expandido, plotter_for_extra_info = extra_info_plotter)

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
                "padding": "1rem",
                # "minWidth": ancho_columna,
                # "maxWidth": ancho_columna,
                "flex": "0 0 auto"
            }),
            width=col_width,
            style={"flex": "0 0 auto", "padding": "0"}  # Reafirma el comportamiento fijo
        )
        columnas.append(columna)

    # CONTENEDOR FINAL
    if num_columnas == 1:
        return html.Div(
            dbc.Row(columnas, className="g-4"),
            style={"width": "100%", "padding": "1rem"}
        )
    else:
        return html.Div(
            html.Div(
                columnas,
                style={
                    "display": "flex",
                    "flexWrap": "nowrap",
                    "overflowX": "auto",
                    "gap": "1rem"
                }
            ),
            style={
                "width": "100%",
                "padding": "1rem",
                "overflowX": "auto"
            }
        )




