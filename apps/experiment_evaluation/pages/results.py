import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from dash import html, dcc, callback, Input, Output, register_page
import modulos.experiment_evaluation_graphics.graficas_de_evaluacion_por_experimento as gepe
import json
import os
from config.config_loader import CONFIG

register_page(__name__, path="/results")

layout = html.Div([
    html.Div([
        dbc.Button("Volver al Menú", href="/", color="secondary", className="me-2"),
    ], className="mt-4 d-flex justify-content-center"),

    html.Div(id='graphics-output', className="mt-4")
])

# def experiment_translator(name_of_experiment):
#     translator = {'6m' :'f64789849ec0007f53dc722e43836d28', 
#                  '4m' : 'f64789849ec0007f53dc722e43836d28',
#                  '3m' : 'f64789849ec0007f53dc722e43836d28'}
    




# Paleta de colores personalizada
def color_from_index(index):
    base_colors = ["#8e44ad", "#2980b9", "#16a085", "#d35400", "#c0392b"]
    return base_colors[index % len(base_colors)]

# Esta es la función que puedes reemplazar por la tuya
# def generar_grafica_personalizada(experiment_definition, tipo_grafica, expandido=False):
#     experiment_hash = experiment_definition['experiments']
#     id_units_list =  experiment_definition['units_input']
#     parameter = experiment_definition["parameter_input"]
#     metric = experiment_definition["metric_input"] + "@"
#     ep = gepe.ExperimentEvaluationPlotter(experiment_hash, id_units_list, parameter, metric)

#     estilo = {
#         "width": "100%" if expandido else "none",
#         "height": "35%",  # Puedes reducirlo si quieres que sea más bajo
#         # "maxWidth": "1000px" if expandido else "none",  # límite superior para que no se vea gigante
#         "margin": "auto"  # centra el gráfico
#     }

#     if tipo_grafica == "evaluation":
#         fig = ep.evaluation_plot()
#         return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

#     elif tipo_grafica == "audition" :
#         try:
#             fig1, fig2 = ep.audition_plot(max_from_best = experiment_definition['max_from_best_input'],
#                                          threshold_value = experiment_definition['threshold_input'])
#             return html.Div([
#                 dcc.Graph(figure=fig1, config={"responsive": True}, style=estilo),
#                 dcc.Graph(figure=fig2, config={"responsive": True}, style=estilo)
#             ])
#         except:
#             return html.Div("Parámetros para Audition incorrectos.")
        
#     elif tipo_grafica == "evaluation_size":
#         fig = ep.plot_evaluation_size_and_positive_labels()
#         return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)
        
#     elif tipo_grafica == "rules":
#         try:
#             fig = ep.plot_rules(rule_dict = experiment_definition['rules'], max_from_best = experiment_definition['max_from_best_input'],
#                                threshold_value = experiment_definition['threshold_input'])
#             return dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)
#         except:
#             return html.Div("Parámetros para Rules incorrectos.")            

#     else:
#         return html.Div("Tipo de gráfica no reconocido.")



def generar_grafica_personalizada(experiment_definition, expandido=False, color="#888"):
    experiment_hash = experiment_definition['experiments']
    id_units_list = experiment_definition['units_input']
    parameter = experiment_definition["parameter_input"]
    metric = experiment_definition["metric_input"] + "@"

    max_from_best = float(experiment_definition.get('max_from_best_input',float('nan')))
    threshold = float(experiment_definition.get('threshold_input',float('nan')))
    # ep = gepe.ExperimentEvaluationPlotter(experiment_hash, id_units_list, parameter, metric)
    ep = gepe.ExperimentEvaluationPlotter(experiment_hash, parameter, metric, subset_name = id_units_list)

    estilo = {
        "width": "100%" if expandido else "none",
        "height": "60%",
        "margin": "auto"
    }

    graficas = []
    for tipo, activo in experiment_definition.get("graph_type", {}).items():
        if not activo:
            continue

        subtitulo = tipo
        if tipo.lower() == "audition":
            subtitulo += f" (threshold={experiment_definition.get('threshold_input', '?')}, max={experiment_definition.get('max_from_best_input', '?')})"

        if tipo == "evaluation":
            fig = ep.evaluation_plot()
            cuerpo = dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

        elif tipo == "audition":
            try:
                print(f"""AUDITION PARAMETERS = {experiment_definition["max_from_best_input"]}, {experiment_definition['threshold_input']}""")
                fig1, fig2 = ep.audition_plot(
                    max_from_best = max_from_best,
                    threshold_value = threshold
                )
                cuerpo = html.Div([
                    dcc.Graph(figure=fig1, config={"responsive": True}, style=estilo),
                    dcc.Graph(figure=fig2, config={"responsive": True}, style=estilo)
                ])
            except:
                cuerpo = html.Div("Parámetros para Audition incorrectos.")

        elif tipo == "evaluation_size":
            fig = ep.plot_evaluation_size_and_positive_labels()
            cuerpo = dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)

        elif tipo == "rules":
            try:
                fig = ep.plot_rules(
                    rule_dict=experiment_definition['rules']
                )
                print("AQUI SI LLEGA")
                cuerpo = dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)
                print("AQUI NO LLEGA")
            except:
                cuerpo = html.Div("Parámetros para Rules incorrectos.")

        else:
            cuerpo = html.Div("Tipo de gráfica no reconocido.")

        graficas.append(html.Div([
            html.Div(style={
                "height": "4px",
                "backgroundColor": color,
                "opacity": "0.6",
                "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                "margin": "0.75rem 0",
                "borderRadius": "2px"
            }),
            html.H6(subtitulo, style={"color": f"{color}AA", "fontSize": "1.2rem", "fontWeight": "bold"}),
            cuerpo
        ], className="mb-4"))

    # Siempre agregar Regret Analysis al final
    if experiment_definition.get("graph_type", {}).get("audition") and experiment_definition.get("graph_type", {}).get("rules"):
        # Generar gráfica de Regret Analysis
        try:
            fig = ep.plot_regret_analysis()
            graficas.append(html.Div([
                html.Div(style={
                    "height": "4px",
                    "backgroundColor": color,
                    "opacity": "0.6",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                    "margin": "0.75rem 0",
                    "borderRadius": "2px"
                }),
                html.H6("Regret Analysis", style={"color": f"{color}AA", "fontSize": "1.2rem", "fontWeight": "bold"}),
                dcc.Graph(figure=fig, config={"responsive": True}, style=estilo)
            ], className="mb-4"))
        except:
            graficas.append(html.Div("No se pudo generar Regret Analysis."))

    return html.Div(graficas)



def guardar_app_data_en_archivo(data, filename="app_data_debug.txt"):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False))


# @callback(
#     Output('graphics-output', 'children'),
#     Input('app-store', 'data'),
#     prevent_initial_call=False
# )
# def mostrar_graficas(app_data):
#     if not app_data:
#         return html.Div("No hay datos para mostrar.")

#     guardar_app_data_en_archivo(app_data)    

#     columnas = []
#     num_experimentos = len(app_data)
#     col_width = max(12 // num_experimentos, 3)
#     modo_expandido = num_experimentos == 1

#     for idx, exp in enumerate(app_data):
#         color = color_from_index(idx)
#         titulo_exp = f"{exp['experiments']} | {exp['units_input']} | {exp['metric_input']} | {exp['parameter_input']}"
#         graficas = []

#         for tipo, activo in exp.get("graph_type", {}).items():
#             if not activo:
#                 continue

#             subtitulo = tipo
#             if tipo.lower() == "audition":
#                 subtitulo += f" (threshold={exp.get('threshold_input', '?')}, max={exp.get('max_from_best_input', '?')})"

#             grafica = generar_grafica_personalizada(exp, tipo, expandido=modo_expandido)

#             graficas.append(html.Div([
#                 html.Div(style={
#                     "height": "4px",
#                     "backgroundColor": color,
#                     "opacity": "0.6",
#                     "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
#                     "margin": "0.75rem 0",
#                     "borderRadius": "2px"
#                 }),
#                 html.H6(subtitulo, style={"color": f"{color}AA", "fontSize": "1.2rem", "fontWeight": "bold"}),
#                 grafica
#             ], className="mb-4"))


#         columna = dbc.Col(
#             html.Div([
#                 html.H4(titulo_exp, style={"color": color, "fontSize": "1.6rem", "fontWeight": "bold"}),
#                 *graficas
#             ], style={
#                 "border": f"2px solid {color}",
#                 "borderRadius": "10px",
#                 "padding": "1rem"
#             }),
#             width=col_width,
#             # style={"padding": "0"} if num_experimentos == 2 else {}
#         )

#         columnas.append(columna)

    

#     if num_experimentos == 1:
#         return html.Div(dbc.Row(columnas, className="g-4"))

#     # elif num_experimentos == 2:
#     #     # Dos columnas: que ocupen todo el ancho sin scroll y sin espacio extra
#     #     return html.Div(dbc.Row(columnas, className="g-4"), style={"width": "100%"})

#     else:
#         # 3 o más: scroll horizontal
#         return html.Div(
#             dbc.Row(columnas, className="g-4", style={"flexWrap": "nowrap"}),
#             style={
#                 "overflowX": "auto",
#                 "whiteSpace": "nowrap",
#                 "display": "flex",
#                 "gap": "1rem",
#                 "paddingBottom": "1rem"
#             }
#         )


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
    num_experimentos = len(app_data)

    width_config = CONFIG.get('width', None)  # valor opcional del config
    if width_config is not None:
        col_width = width_config
    else:
        col_width = max(12 // num_experimentos, 3)  #  por defecto
        
    modo_expandido = num_experimentos == 1

    for idx, exp in enumerate(app_data):
        color = color_from_index(idx)
        hash_buscado = exp['experiments']
        nombre_experimento  = CONFIG['translator'][hash_buscado]
        titulo_exp = f"{nombre_experimento} | {exp['units_input']} | {exp['metric_input']} | {exp['parameter_input']}"

        bloque_graficas = generar_grafica_personalizada(exp, expandido=modo_expandido, color=color)

        columna = dbc.Col(
            html.Div([
                html.H4(titulo_exp, style={"color": color, "fontSize": "1.6rem", "fontWeight": "bold"}),
                bloque_graficas
            ], style={
                "border": f"2px solid {color}",
                "borderRadius": "10px",
                "padding": "1rem"
            }),
            width=col_width
        )

        columnas.append(columna)

    if num_experimentos == 1:
        return html.Div(dbc.Row(columnas, className="g-4"))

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




    
