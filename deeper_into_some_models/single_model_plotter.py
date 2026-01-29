from MyBase import SingleModelAnalyzer
from sqlalchemy import create_engine,  text, bindparam
import pandas as pd
from carga_de_datos import DataLoader as dl
import plotly.graph_objects as go
from scipy.stats import gaussian_kde
import numpy as np

import re

def plot_precision_recall(df, title="Precision vs Recall por parámetro", show_plot = False, return_plot =  True):
    # Extraer el número de la columna 'parameter'
    df = df.copy()
    df["parameter_num"] = df["parameter"].apply(lambda x: int(re.search(r"\d+", str(x)).group()))
    df["pct_selected"] = df["parameter_num"] / df["total_cohorte"]
    
    # Crear etiquetas para el eje X con valor y porcentaje
    df["x_label"] = df["parameter_num"].astype(str) + " (" + (df["pct_selected"] * 100).round(1).astype(str) + "%)"

    # Ordenar por parameter_num para mantener coherencia en X
    df = df.sort_values("parameter_num")

    # Filtrar por métrica
    df_precision = df[df["metric"] == "precision@"]
    df_recall = df[df["metric"] == "recall@"]

    # Crear figura
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=df_precision["x_label"],
        y=df_precision["stochastic_value"],
        mode='lines+markers',
        name='Precision',
        line=dict(color='blue')
    ))

    fig.add_trace(go.Scatter(
        x=df_recall["x_label"],
        y=df_recall["stochastic_value"],
        mode='lines+markers',
        name='Recall',
        line=dict(color='orange')
    ))

    fig.update_layout(
        title=title,
        xaxis_title="Parameter (y % de cohorte)",
        yaxis_title="Stochastic Value",
        yaxis=dict(range=[0, 1]),  # <-- Esta línea fija el eje Y de 0 a 1
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
        template="plotly_white"
    )

    if show_plot:
        fig.show()

    if return_plot:
        return fig

def plot_scores_plotly(df_scores,title, show_plot = False, return_plot = True):
    if not {'score', 'label_value'}.issubset(df_scores.columns):
        raise ValueError("El DataFrame debe contener las columnas 'score' y 'label_value'.")

    df_scores['label_value'] = df_scores['label_value'].astype(str)
    colors = ['#636EFA', '#EF553B', '#00CC96', '#AB63FA', '#FFA15A']

    traces = []
    kde_lines = []

    for i, label in enumerate(sorted(df_scores['label_value'].unique())):
        filtered = df_scores[df_scores['label_value'] == label]
        color = colors[i % len(colors)]

        # Histograma normalizado como densidad
        traces.append(
            go.Histogram(
                x=filtered['score'],
                name=f"Label {label}",
                opacity=0.6,
                nbinsx=30,
                histnorm='probability density',
                marker=dict(color=color, line=dict(width=0.5, color='white')),
            )
        )

        # Curva KDE
        if len(filtered) >= 2:
            kde = gaussian_kde(filtered['score'])
            x_vals = np.linspace(filtered['score'].min(), filtered['score'].max(), 200)
            y_vals = kde(x_vals)

            kde_lines.append(
                go.Scatter(
                    x=x_vals,
                    y=y_vals,
                    mode='lines',
                    name=f"KDE Label {label}",
                    line=dict(color=color, width=2, dash='solid'),
                )
            )

    layout = go.Layout(
        title=dict(text=title, x=0.5, font=dict(size=22)),
        xaxis=dict(title=dict(text="Score", font=dict(size=18))),
        yaxis=dict(title=dict(text="Densidad", font=dict(size=18))),
        barmode='overlay',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.4,
            xanchor="center",
            x=0.5,
            font=dict(size=14)
        ),
        template="plotly_white",
        margin=dict(t=80, b=100)
    )

    fig = go.Figure(data=traces + kde_lines, layout=layout)
    if show_plot:
        fig.show()

    if return_plot:
        return fig

def plot_crosstab_table_plotly(df, title=None, show_plot = False, return_plot = True):
    df = df.reset_index()
    headers = list(df.columns)

    # Estilos para encabezado: salmón para la primera, azul para el resto
    header_colors = ['#FFA07A'] + ['#ADD8E6'] * (len(headers) - 1)

    # Construimos los valores por columna
    values = []
    col_widths = []
    max_col_width = 300  # ancho máximo por columna (en px aprox)
    min_col_width = 80   # ancho mínimo

    for col in headers:
        col_data = df[col]
        if pd.api.types.is_numeric_dtype(col_data):
            formatted_col = col_data.round(3).astype(str)
        else:
            formatted_col = col_data.astype(str)

        values.append(formatted_col.tolist())

        # Ancho dinámico estimado: promedio de longitud de cadena * 7 px por char
        avg_len = formatted_col.map(len).mean()
        est_width = min(max(avg_len * 7, min_col_width), max_col_width)
        col_widths.append(est_width)

    # Alternar colores de filas
    n_rows = len(df)
    fill_colors = [['#f9f9f9' if i % 2 == 0 else 'white' for i in range(n_rows)] for _ in headers]

    fig = go.Figure(
        data=[
            go.Table(
                columnwidth=col_widths,
                header=dict(
                    values=headers,
                    fill_color=header_colors,
                    align='left',
                    font=dict(size=12, color='black'),
                    height=30
                ),
                cells=dict(
                    values=values,
                    fill_color=fill_colors,
                    align='left',
                    font=dict(size=11),
                    height=25
                )
            )
        ]
    )

    if title:
        fig.update_layout(
            title=dict(text=title, x=0.5, font=dict(size=16)),
            margin=dict(l=0, r=0, t=60, b=0)
        )

    if show_plot:
        fig.show()
    if return_plot:
        return fig 



def plot_feature_importance_barplot_go(df, feature_col='feature', 
                                       importance_col='feature_importance', title='Feature Importances',
                                       show_plot = False, return_plot = True):
    """
    Gráfico de barras horizontales para feature importances usando plotly.graph_objects.
    
    Args:
        df (pd.DataFrame): DataFrame con columnas feature_col e importance_col.
        feature_col (str): Nombre columna con los nombres de features.
        importance_col (str): Nombre columna con la importancia.
        title (str): Título del gráfico.
    """

    # Ordenar para que las barras aparezcan de menor a mayor (bottom a top)
    df_sorted = df.sort_values(by=importance_col, ascending=False)

    # Escala de color sencilla: desde azul claro a azul oscuro según valor normalizado
    min_val = df_sorted[importance_col].min()
    max_val = df_sorted[importance_col].max()
    range_val = max_val - min_val if max_val > min_val else 1

    def get_color(val):
        # Mapea valor a escala azul: color rgb(198, 219, 239) a rgb(8, 48, 107)
        # Puedes afinar colores si quieres
        norm = (val - min_val) / range_val
        r = int(198 + norm * (8 - 198))
        g = int(219 + norm * (48 - 219))
        b = int(239 + norm * (107 - 239))
        return f'rgb({r},{g},{b})'

    bar_colors = [get_color(v) for v in df_sorted[importance_col]]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=df_sorted[importance_col],
        y=df_sorted[feature_col],
        orientation='h',
        marker_color=bar_colors,
        hovertemplate=f'%{{y}}<br>{importance_col}: %{{x:.3f}}<extra></extra>'
    ))

    fig.update_layout(
        title=dict(text=title, x=0.5, font=dict(size=18)),
        xaxis=dict(title='Importancia', showgrid=True, zeroline=False),
        yaxis=dict(title='', autorange='reversed', tickfont=dict(size=11)),
        margin=dict(l=160, r=20, t=70, b=40),
        plot_bgcolor='white',
        height=40 + 30 * len(df_sorted),  # Ajusta altura con base en número de features
    )

    if show_plot:
        fig.show()
    if return_plot:
        return fig 



class SingleModelGraphics:
    def __init__(self,model_id):
        self.model_id = model_id

        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            query_evaluation_start_time = '''
                    SELECT min(as_of_date) as evaluation_start_time FROM public.results_from_unit_and_finalization_info
                    where model_id = {0}
                '''.format(self.model_id)
            self.evaluation_start_time = pd.read_sql(query_evaluation_start_time,conexion).iloc[0]['evaluation_start_time']
    
            query_model_group = '''
                    SELECT model_group_id  FROM triage_metadata.models 
                    where model_id = {0} limit 1;
                '''.format(self.model_id)
            self.model_group = pd.read_sql(query_model_group,conexion).iloc[0]['model_group_id']       
    
            query_experiment_hash = '''
                    SELECT em.experiment_hash FROM triage_metadata.experiment_models as em
                    JOIN triage_metadata.models m
                    ON em.model_hash = m.model_hash
                    where m.model_id = {0} limit 1;
                '''.format(self.model_id)
            self.experiment_hash = pd.read_sql(query_experiment_hash,conexion).iloc[0]['experiment_hash']

    def _is_model_currently_in_results_table(self,id_units_list):
        '''
            Boolean: True si ls tablas de public tienen los datos necesarios del modelo y unidades
        '''
        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            query_tabla_registro = 'select * from public.actual_results_table;'
            tabla_registro = pd.read_sql(query_tabla_registro,conexion)
        
        return  self.experiment_hash in tabla_registro['experiment_hash'].values and set(id_units_list) <= set(tabla_registro['id_unit'])

    def _update_tables_if_necesary(self,id_units_list):
        '''
            Actualiza las tablas results_with_unit_and_finalization_info  y resultados_predicciones del esquema public en caso de ser necesario 
            para que contengan la información necesaria de la spredicciones del modelo sobre las id_units_list.
        '''
        
        if self._is_model_currently_in_results_table(id_units_list):
            print("El modelo y las unidades sí se encuentran en public.results_with_unit_and_finalization_info , no es necesario agregarlas.")
        else:
            raise ValueError("Por favor actualiza la tabla public.results_from_unit_and_finalization_info con la información necesaria del experimento y unidades. Utilice el módulo carga_de_datos para ello")
            
    
    def scores_for_specific_model_over_specific_units(self, id_units_list, create_aux_table = True,
                                                      predictions_table = 'public.auxiliar_temporal_prediction'):
        '''
            Regresa un df con los scores y labels del modelo sobre el conjunto de carpetas en las id_units_list.
            IMPORTANTE: Si las tablas de public no tienen la información del experimento y unidades requeridas, antes
            de generar los scores, se actualizan estas tablas de public
        '''
        # actualizar las tablas -- y -- de public 
        self._update_tables_if_necesary(id_units_list)

        if create_aux_table :
            data_loader = dl(self.experiment_hash)
            data_loader.create_auxiliar_table(id_units_list)
            
        # los scores y labels
        engine = create_engine("postgresql+psycopg2://")
        
        with engine.begin() as conexion:
            query_scores = text('''
                SELECT score, label_value
                FROM {0} 
                WHERE model_id = {1}
                AND comes_from IN :units_list;
            '''.format(predictions_table, self.model_id)).bindparams(bindparam("units_list", expanding=True))
    
            df_scores = pd.read_sql(query_scores, conexion, params={"units_list": id_units_list})
            
        return df_scores
    
    def plot_scores_for_specific_model_over_specific_units(self, id_units_list, title='', create_aux_table = True,
                                                           predictions_table = 'public.auxiliar_temporal_prediction',  show_plot = False, return_plot = True):
        '''
            Plot de los scores del modelo sobre las unidades en id_units_list. 
            OJO. Este plot tiene la capacidad de cambiar las tablas en public en caso de requerirlo
        '''
        df_scores = self.scores_for_specific_model_over_specific_units(id_units_list, create_aux_table = create_aux_table, 
                                                                       predictions_table = predictions_table)
        title = "Scores del modelo {0} ({1})".format(str(self.model_id), self.evaluation_start_time.date())
        
        fig = plot_scores_plotly(df_scores,title, show_plot = False, return_plot = True)
        
        if show_plot:
            fig.show()
        if return_plot:
            return fig
        

    def crosstab_for_specific_model_over_specific_units(self,id_units_list,rank_column = 'rank_abs_no_ties', rank_threshold = 100, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction'):
        '''
            IMPORTANTE : si create_aux_table  = False, entonces el usuario se debe de asegurar manualmente que el contenido de 
            la tabla public.auxiliar_temporal_prediction es adecuado para el cross tab que desea.
        '''
        self._update_tables_if_necesary(id_units_list)
        # _update_taables_if_necesary no actualiza si id_units_list <= set(comes_from)
        # por lo que hay que hacer nuevo ranking considerando solo las carpetas en id_units_list


        if create_aux_table :
            data_loader = dl(self.experiment_hash)
            data_loader.create_auxiliar_table(id_units_list)
        
        project_path = "s3://egobiernoytp-conjusticia-zacatecas/triage_output/"
        thresholds = {rank_column : rank_threshold }
        
        db_conn  = create_engine("postgresql+psycopg2://")
        # hacemos el cross tabs basado en eta tabla auxiliar
        model_analyzer = SingleModelAnalyzer(self.model_id, db_conn)
        df_crosstab = model_analyzer.crosstabs_pos_vs_neg(project_path, thresholds,  push_to_db=False, 
                                                          predictions_table = predictions_table)
        
        
        
        return df_crosstab
    
    
    def plot_crosstabs_for_specific_model_over_specific_units(self,id_units_list,rank_column = 'rank_abs_no_ties', rank_threshold = 100,title = '', create_aux_table = True, show_plot = False, return_plot = True):
        '''
        '''
        df_crosstab = self.crosstab_for_specific_model_over_specific_units(id_units_list, rank_column, rank_threshold , create_aux_table)
        title = "Crosstab del modelo {0} ({2}) sobre el top {1}".format(str(self.model_id), str(rank_threshold), self.evaluation_start_time.date())

        db_conn  = create_engine("postgresql+psycopg2://")
        # hacemos el cross tabs basado en eta tabla auxiliar
        model_analyzer = SingleModelAnalyzer(self.model_id, db_conn)
        df_display = model_analyzer.display_crosstabs_pos_vs_neg(
            threshold_type='rank_abs_no_ties',
            threshold= rank_threshold,
            df= df_crosstab,  
            display_n_features=30,
            support_threshold=0.2,
            return_df=True,
            show_plot=False
        )
            
        fig = plot_crosstab_table_plotly(df_display, title, show_plot = False , return_plot = True)

        if show_plot:
            fig.show()
        if return_plot:
            return fig


    def rayid_curve(self,id_units_list, top_k = 3000, evaluation_table = 'public.new_evaluation'):
        '''
        '''
        evaluated_units = '_'.join([str(unit) for unit in sorted(id_units_list)])
        query_rayid_curve = text('''
            SELECT
                *
            FROM {0} 
            WHERE parameter ILIKE '%abs%'
            AND CAST( split_part(parameter, '_', 1) AS INTEGER) <= {1}
            AND model_id = {2}
            AND evaluated_units = '{3}'
        '''.format(evaluation_table,top_k, self.model_id, evaluated_units))
        
        engine = create_engine("postgresql+psycopg2://")
        
        with engine.begin() as conexion:
            df_evaluation = pd.read_sql(query_rayid_curve, conexion)

        return df_evaluation

    def plot_rayid_curve(self,id_units_list, top_k = 3000, evaluation_table = 'public.new_evaluation', show_plot = False , return_plot = True):
        '''
        '''
        df_raid_curve = self.rayid_curve(id_units_list, top_k, evaluation_table)
        title = "Curva de Rayid del modelo {0} ({1})".format(str(self.model_id), self.evaluation_start_time.date())
        fig = plot_precision_recall(df_raid_curve, title ,  show_plot = False , return_plot = True) 

        if show_plot:
            fig.show()
        if return_plot:
            return fig


    def feature_importance(self):
        '''
        '''
        db_conn  = create_engine("postgresql+psycopg2://")
        # hacemos el cross tabs basado en eta tabla auxiliar
        model_analyzer = SingleModelAnalyzer(self.model_id, db_conn)
        
        df_individual_feature_importance = model_analyzer.get_feature_importances()
        df_group_feature_importance = model_analyzer.get_feature_group_importances()

        return df_individual_feature_importance,  df_group_feature_importance

    def plot_feature_importance(self, show_plot = False , return_plot = True):
        '''
        '''
        df_individual_feature_importance,  df_group_feature_importance = self.feature_importance()
        title1 = "Feature importance individual del modelo {0} ({1})".format(str(self.model_id), self.evaluation_start_time.date())
        title2 = "Feature importance por grupo del modelo {0} ({1})".format(str(self.model_id), self.evaluation_start_time.date())
        fig1 = plot_feature_importance_barplot_go(df_individual_feature_importance, title = title1,  show_plot = False , return_plot = True)
        fig2 = plot_feature_importance_barplot_go(df_group_feature_importance ,title = title2, importance_col= 'importance_aggregate',  feature_col = 'feature_group', show_plot = False , return_plot = True)

        if show_plot:
            fig1.show
            fig2.show
        if return_plot:

            return fig1, fig2
        
    
    