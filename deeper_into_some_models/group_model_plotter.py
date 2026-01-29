from MyBase import SingleModelAnalyzer
from sqlalchemy import create_engine,  text, bindparam
import pandas as pd
from carga_de_datos import DataLoader as dl
import plotly.graph_objects as go
from scipy.stats import gaussian_kde
import numpy as np

import plotly.graph_objects as go
import pandas as pd
import numpy as np
import plotly.express as px
from itertools import cycle

import plotly.graph_objects as go
import pandas as pd
import numpy as np
import plotly.express as px
from itertools import cycle

def graficar_tiempos_fin_topk_hist_plotly(data, title = 'Distribución de meses en finalizar (por fecha de corte)', show_plot=False, return_plot=True):
    df = data.copy()
    df['as_of_date'] = pd.to_datetime(df['as_of_date'])
    df['mes'] = df['as_of_date'].dt.to_period('M').dt.to_timestamp()
    df['mes_str'] = df['mes'].dt.strftime('%Y-%m-%d')

    max_y = int(df['meses_en_finalizar'].max()) + 2

    # Ordenar fechas
    fechas_ordenadas = sorted(df['mes_str'].unique())

    fig = go.Figure()

    # Agregar un boxplot por fecha
    for mes in fechas_ordenadas:
        subset = df[df['mes_str'] == mes]
        fig.add_trace(go.Box(
            y=subset['meses_en_finalizar'],
            name=mes,
            boxmean=True,
            boxpoints='outliers',
            marker_color='steelblue',
            line_color='darkblue',
            showlegend=False
        ))

        # Agregar total de observaciones arriba del boxplot
        total = len(subset)
        fig.add_trace(go.Scatter(
            x=[mes],
            y=[subset['meses_en_finalizar'].max() + 1],  # un poco arriba del valor máximo
            text=[f'Total: {total}'],
            mode='text',
            showlegend=False
        ))

    # Layout
    fig.update_layout(
        title=title,
        xaxis_title='Fecha de predicción',
        yaxis_title='Meses en finalizar',
        xaxis_tickangle=-90,
        height=600,
        width=1000,     
        yaxis=dict(
            tickmode='linear',
            tick0=0,
            dtick=1,
            range=[0, max_y],
        )
    )


    if show_plot:
        fig.show()

    if return_plot:
        return fig




def graficar_persistencia_topk(df, top_k,title = '' ,  show_plot=False, return_plot=True):

    pivot_df = df.pivot_table(
        index='month_of_the_model',
        columns='months_persisting',
        values='entity_id',
        aggfunc='count',
        fill_value=0
    ).sort_index(axis=0).sort_index(axis=1)

    # Traducir y formatear los nombres de los meses al español
    month_map = {
        'January': 'Enero', 'February': 'Febrero', 'March': 'Marzo',
        'April': 'Abril', 'May': 'Mayo', 'June': 'Junio',
        'July': 'Julio', 'August': 'Agosto', 'September': 'Septiembre',
        'October': 'Octubre', 'November': 'Noviembre', 'December': 'Diciembre'
    }
    
    pivot_df.index = pivot_df.index.to_series().dt.strftime('%B %Y').apply(
        lambda x: month_map.get(x.split()[0], x.split()[0]) + ' ' + x.split()[1]
    )


    # Renombrar columnas con etiquetas legibles
    pivot_df.columns = [
        'Nuevas' if i == 0 else f'{i} mes(es) persistiendo'
        for i in pivot_df.columns
    ]

    fig = px.imshow(
        pivot_df,
        text_auto=True,
        aspect='auto',
        labels=dict(x="Nivel de persistencia", y="Mes del modelo", color="Cantidad de carpetas"),
        title=f"Matriz de persistencia de carpetas en el top {top_k}",
        color_continuous_scale="Blues"
    )

    fig.update_layout(
        title = title,
        yaxis_autorange="reversed",
        yaxis=dict(
            tickmode='array',
            tickvals=list(range(len(pivot_df.index))),
            ticktext=pivot_df.index.tolist()
        )
    )

    if show_plot:
        fig.show()

    if return_plot:
        return fig



def plot_feature_importance_over_time(df, title='Probando título', show_plot=False, return_plot=True):
    df['evaluation_start_time'] = pd.to_datetime(df['evaluation_start_time'])

    # ==================== Cálculo de promedios y orden deseado ====================
    feature_means = df.groupby('feature')['feature_importance'].mean()
    feature_to_group = df.drop_duplicates(subset='feature')[['feature', 'feature_group']].set_index('feature')['feature_group']

    # Asignar cada feature a su grupo
    group_to_features = {}
    for feature, group in feature_to_group.items():
        group_to_features.setdefault(group, []).append(feature)

    # Ordenar features dentro de cada grupo por promedio descendente
    for group, features in group_to_features.items():
        group_to_features[group] = sorted(features, key=lambda f: -feature_means[f])

    # Ordenar grupos por la feature más importante que contienen
    group_order = sorted(
        group_to_features.keys(),
        key=lambda g: -max(feature_means[f] for f in group_to_features[g])
    )

    # ==================== Asignación de colores ====================
    palette = px.colors.qualitative.Dark24 + px.colors.qualitative.Plotly + px.colors.qualitative.Set3
    color_cycle = cycle(palette)
    group_color_map = {group: next(color_cycle) for group in group_order}

    # ==================== Opacidad relativa por grupo ====================
    opacity_map = {}

    min_opacity, max_opacity = 0.2, 1.0

    for group, features in group_to_features.items():
        values = [feature_means[f] for f in features]
        values = np.array(values)

        if values.ptp() == 0:
            # Si todas las curvas del grupo tienen el mismo valor
            for f in features:
                opacity_map[f] = max_opacity
        else:
            norm = (values - values.min()) / (values.ptp() + 1e-9)
            for i, f in enumerate(features):
                opacity_map[f] = min_opacity + (max_opacity - min_opacity) * norm[i]


    # ==================== Crear figura ====================
    fig = go.Figure()

    for group in group_order:
        for feature in group_to_features[group]:
            sub_df = df[df['feature'] == feature]
            color = group_color_map[group]
            opacity = opacity_map[feature]

            # Texto más corto para la leyenda
            short_name = feature.rsplit('_', 1)[0]
            
            fig.add_trace(go.Scatter(
                x=sub_df['evaluation_start_time'],
                y=sub_df['feature_importance'],
                mode='lines',
                name=short_name,
                line=dict(color=color),
                opacity=opacity,
                showlegend=True
            ))

    # ==================== Leyenda inferior (manual) ordenada ====================
    n_cols = 6
    n_rows = int(np.ceil(len(group_order) / n_cols))
    dx = 1.2 / n_cols  # ← Se extiende más allá del ancho del gráfico
    dy = 0.08

    legend_shapes = []
    legend_annotations = []

    for idx, group in enumerate(group_order):
        row = idx // n_cols
        col = idx % n_cols
        x0_i = col * dx + 0.02
        x1_i = x0_i + dx * 0.75
        y0_i = -0.18 - dy * row
        y1_i = y0_i + 0.025

        color = group_color_map[group]

        legend_shapes.append(dict(
            type="rect",
            xref="paper", yref="paper",
            x0=x0_i, x1=x1_i,
            y0=y0_i, y1=y1_i,
            fillcolor=color,
            line=dict(width=0),
        ))

        legend_annotations.append(dict(
            xref="paper", yref="paper",
            x=(x0_i + x1_i) / 2,
            y=y0_i - 0.035,
            text=group,
            showarrow=False,
            font=dict(size=10),
            xanchor='center'
        ))

    # ==================== Layout final ====================
    fig.update_layout(
        title=title,
        xaxis_title='Evaluation Start Time',
        yaxis_title='Feature Importance',
        shapes=legend_shapes,
        annotations=legend_annotations,
        margin=dict(l=80, r=200, b=50 + n_rows * 50, t=60),
        height=600 + n_rows * 20,
        legend=dict(
            orientation="v",
            xanchor="left",
            font=dict(size=9),
            tracegroupgap=0
        )
    )

    if show_plot:
        fig.show()

    if return_plot:
        return fig



class GroupModelGraphics:
    def __init__(self,model_group_id):
        self.model_group_id = model_group_id

        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            query_models = '''
                    select distinct ne.model_id, evaluation_start_time, experiment_hash from public.new_evaluation ne 
                    join triage_metadata.models m 
                    on m.model_id = ne.model_id 
                    where m.model_group_id = {0};
                '''.format(self.model_group_id)
            self.models = pd.read_sql(query_models,conexion)
            
        self.experiment_hash = self.models['experiment_hash'].iloc[0]

    def feature_importance(self):

        list_df_individual_importance = []
        list_df_group_importance = []
        
        db_conn  = create_engine("postgresql+psycopg2://")
        for model_id in self.models['model_id']:
            
            # Feature importance de variables agrupadas
            model_analyzer = SingleModelAnalyzer(model_id, db_conn)
            list_df_group_importance.append( model_analyzer.get_feature_group_importances())

            # Feature importance de variable individuales

            # get feature group names
            q = f"""
                select 
                    config->'feature_aggregations' as feature_groups
                from triage_metadata.experiments where experiment_hash = '{self.experiment_hash}'
            """
    
            feature_groups = [i['prefix'] for i in pd.read_sql(q, db_conn)['feature_groups'].iloc[0]]
            feature_groups
            case_part = ''
            for fg in feature_groups:
                case_part = case_part + "\nWHEN feature like '{fg}%%' THEN '{fg}'".format(fg=fg)
    
            # get feature group importances
            df_importance_model = pd.read_sql("""
                    select 
                        model_id,
                        feature,
                        feature_importance,
                        CASE {0}
                        ELSE 'No feature group'
                        END as feature_group
                    FROM train_results.feature_importances
                    WHERE model_id = {1}
                """.format(case_part, model_id), db_conn)
                                              
            list_df_individual_importance.append(df_importance_model)

        df_individual_importance = pd.concat(list_df_individual_importance, ignore_index=True)
        df_group_importance = pd.concat(list_df_group_importance, ignore_index=True)

        
        df_individual_importance = pd.merge(left = df_individual_importance, right = self.models[['model_id','evaluation_start_time']], on = 'model_id', how = 'left')
        df_group_importance = pd.merge(left = df_group_importance, right = self.models[['model_id','evaluation_start_time']], on = 'model_id', how = 'left')
        
        
        
        return df_individual_importance, df_group_importance

    def plot_feature_importance(self,  show_plot = False, return_plot = True):
        '''
        '''
        df_individual_importance, df_group_importance = self.feature_importance()
        title = "Feature Importances del grupo de modelos {0}".format(self.model_group_id)

        fig1 = plot_feature_importance_over_time(df_individual_importance, title= title, show_plot = False, return_plot = True)

        if show_plot:
            fig1.show()

        if return_plot:
            return fig1

    def _is_model_currently_in_results_table(self,id_units_list):
        '''
            Boolean: True si ls tablas de public.results_with_unit_and_finalization_info tienen los datos necesarios del modelo y unidades
        '''
        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            query_tabla_registro = 'select * from public.actual_results_table;'
            tabla_registro = pd.read_sql(query_tabla_registro,conexion)
        
        return  self.experiment_hash in tabla_registro['experiment_hash'].values and set(id_units_list) <= set(tabla_registro['id_unit'])

    def _update_tables_if_necesary(self,id_units_list):
        '''
            Actualiza las tablas public.results_with_unit_and_finalization_info  y resultados_predicciones del esquema public en caso de ser necesario 
            para que contengan la información necesaria de la spredicciones del modelo sobre las id_units_list.
        '''
        
        if self._is_model_currently_in_results_table(id_units_list):
            print("El modelo y las unidades sí se encuentran en public.results_with_unit_and_finalization_info , no es necesario agregarlas.")
        else:
            raise ValueError("Por favor actualiza la tabla public.results_from_unit_and_finalization_info con la información necesaria del experimento y unidades. Utilice el módulo carga_de_datos para ello")
    
    def persistencia_en_predicciones(self,id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction'):
        '''
         IMPORTANTE : si create_aux_table  = False, entonces el usuario se debe de asegurar manualmente que el contenido de 
            la tabla public.auxiliar_temporal_prediction (o la que proporcione) es adecuado para ver la persistencia que desea.
        '''
        
        self._update_tables_if_necesary(id_units_list)
        
        if create_aux_table:
            data_loader = dl(self.experiment_hash)
            data_loader.create_auxiliar_table(id_units_list)

        query_results_for_specific_model = '''
        DROP TABLE IF EXISTS results_for_specific_model;
        create temp table results_for_specific_model as
        with 
        models as (
        	select 
        		distinct(m.model_id) as model_id
        	from triage_metadata.models m
        	where m.model_group_id = {0}
        )
        select 
            p.*
        from {1} p 
        inner join models m
        on p.model_id  = m.model_id;
        '''.format(self.model_group_id, predictions_table)

        query_topk_specific_model= '''
        DROP TABLE IF EXISTS topk_specific_model;
        create temp table 
        topk_specific_model as 
        select * from results_for_specific_model where rank_abs_no_ties <=  {0};
        '''.format(top_k)

        query_persistence = '''
        select
            DISTINCT tk.model_id, tk.entity_id, date_trunc('month',as_of_date) as month_of_the_model, score
        from topk_specific_model as tk; '''

        engine = create_engine("postgresql+psycopg2://")
        conexion = engine.connect()
        
        conexion.execute(text(query_results_for_specific_model))
        conexion.execute(text(query_topk_specific_model))
        # creación del df
        df_top = pd.read_sql(query_persistence,conexion)
        
        conexion.close()

        df_top['month_of_the_model'] = pd.to_datetime(df_top['month_of_the_model'])
        df_top = df_top.sort_values(['entity_id', 'month_of_the_model'])
        
        # Encuentra el primer mes en que aparece cada carpeta
        first_seen = df_top.groupby('entity_id')['month_of_the_model'].min().reset_index()
        first_seen.columns = ['entity_id', 'first_seen_month']
        
        # Une al dataframe original
        df_top = df_top.merge(first_seen, on='entity_id')
        
        # Calcula la diferencia en meses
        df_top['months_persisting'] = (
            (df_top['month_of_the_model'].dt.to_period('M') - df_top['first_seen_month'].dt.to_period('M')).apply(lambda x: x.n)
        )
        return df_top

    def plot_persistencia_en_predicciones(self,id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction', show_plot = False, return_plot = True ):
        '''
        '''
        df_persistencia = self.persistencia_en_predicciones(id_units_list = id_units_list,
                                                            top_k = top_k , create_aux_table = create_aux_table, 
                                                           predictions_table = predictions_table)
        
        title = "Persistencia del top {0} de carpetas en las predicciones del modelo {1}".format(top_k,self.model_group_id)
        fig = graficar_persistencia_topk(df_persistencia, top_k , title = title, show_plot = False, return_plot = True)
        

        if show_plot:
            fig.show()

        if return_plot:
            return fig


    def distribucion_tiempos_fin(self, id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction'):
        '''
        '''
        self._update_tables_if_necesary(id_units_list)
        
        if create_aux_table:
            data_loader = dl(self.experiment_hash)
            data_loader.create_auxiliar_table(id_units_list)

    
        query_results_for_specific_model = '''
        DROP TABLE IF EXISTS results_for_specific_model;
        create temp table results_for_specific_model as
        with 
        models as (
        	select 
        		distinct(m.model_id) as model_id
        	from triage_metadata.models m
        	where m.model_group_id = {0}
        )
        select 
            p.*
        from {1} p 
        inner join models m
        on p.model_id  = m.model_id;
        '''.format(self.model_group_id, predictions_table)

        query_topk_specific_model= '''
        DROP TABLE IF EXISTS topk_specific_model;
        create temp table 
        topk_specific_model as 
        select * from results_for_specific_model where rank_abs_no_ties <=  {0};
        '''.format(top_k)
        
        query_distribucion_tiempo_finlaizaciones = '''
        with full_distribucion_finlaizacionesas as (
        select 
        	ac.entity_id,
        	ac.as_of_date,
        	sum(case when e.tipo_evento = 'finalizada' then 1 else 0 end) >= 1 as finaliza_en_algun_momento,
        	min(
        	    case 
        	        when e.tipo_evento = 'finalizada' 
        	        then extract(day from e.date - ac.as_of_date)::float / 30.44
        	        else null
        	    end
        	) as meses_en_finalizar
        from topk_specific_model as ac
        left join ontology.corrected_eventos as e
        on ac.entity_id = e.entity_id
        and e.date >= ac.as_of_date 
        group by ac.entity_id, ac.as_of_date
        )
        select 
        	DISTINCT entity_id, as_of_date, meses_en_finalizar
        from full_distribucion_finlaizacionesas
        where finaliza_en_algun_momento is true;
        '''
    
        # creando la conexion y la tabla temporal
        engine = create_engine("postgresql+psycopg2://")
        conexion = engine.connect()

        
        conexion.execute(text(query_results_for_specific_model))
        conexion.execute(text(query_topk_specific_model))
        
        # creación del df
        df_tiempos_fin = pd.read_sql(query_distribucion_tiempo_finlaizaciones,conexion)
    
        conexion.close()    

        return df_tiempos_fin

    def plot_distribucion_tiempos_fin(self, id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction', show_plot = False, return_plot = True):
        '''
        '''
        df_tiempos_fin = self.distribucion_tiempos_fin(id_units_list = id_units_list, top_k = top_k ,
                                                       create_aux_table = create_aux_table, predictions_table = predictions_table)

        title = "Tiempo en que tarda en finalizar el top {0} elegidas por el modelo {1}".format(top_k,self.model_group_id)
        fig = graficar_tiempos_fin_topk_hist_plotly(df_tiempos_fin,title = title, show_plot = False, return_plot = True)

        if show_plot:
            fig.show()

        if return_plot:
            return fig

        
        