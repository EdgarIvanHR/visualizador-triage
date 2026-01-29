from modulos.triage_modificado.post_modeling.MyBase import SingleModelAnalyzer
from sqlalchemy import create_engine,  text, bindparam
import pandas as pd
from modulos.table_generator.carga_de_datos import DataLoader as dl
import numpy as np

from modulos.models_evaluation_graphics.model_group_graph_functions import(
graficar_tiempos_fin_topk_hist_plotly,
graficar_persistencia_topk,
plot_aggregated_feature_importance_over_time,
plot_feature_importance_over_time
)


from config.config_loader import CONFIG


class GroupModelGraphics:
    def __init__(self,model_group_id):
        self.model_group_id = model_group_id

        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            query_models = f'''
                    select distinct ne.model_id, ne.evaluation_start_time, mo.experiment_hash from {CONFIG['evaluation_table']} ne 
                    join triage_metadata.models m 
                    on m.model_id = ne.model_id 
                    join triage_metadata.experiment_models mo
                    on mo.model_hash = m.model_hash
                    where m.model_group_id = {self.model_group_id};
                '''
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

        title_aggregeted_fi = "Feature Importances AGREGADO del grupo de modelos {0}".format(self.model_group_id)
        fig2 = plot_aggregated_feature_importance_over_time(df_group_importance, title= title_aggregeted_fi, show_plot = False, return_plot = True)

        if show_plot:
            fig1.show()
            fig2.show()

        if return_plot:
            return [fig1, fig2]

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
    
    def persistencia_en_predicciones(self,id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction2'):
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
            DISTINCT tk.entity_id, as_of_date, score
        from topk_specific_model as tk; '''


        engine = create_engine("postgresql+psycopg2://")
        conexion = engine.connect()
        
        conexion.execute(text(query_results_for_specific_model))
        conexion.execute(text(query_topk_specific_model))
        # creación del df
        df_top = pd.read_sql(query_persistence,conexion)
        
        conexion.close()

        df_top['as_of_date'] = pd.to_datetime(df_top['as_of_date'])
        fechas_ordenadas = sorted(df_top['as_of_date'].unique())
        fecha_a_idx = {fecha: idx for idx, fecha in enumerate(fechas_ordenadas)}
    
        df_top['fecha_idx'] = df_top['as_of_date'].map(fecha_a_idx)
    
        # Calcular persistencia como racha consecutiva
        df_top = df_top.sort_values(['entity_id', 'fecha_idx'])
    
        persistencias = []
        for entity, subdf in df_top.groupby('entity_id'):
            last_idx = None
            streak = 0
            for _, row in subdf.iterrows():
                if last_idx is not None and row['fecha_idx'] == last_idx + 1:
                    streak += 1
                else:
                    streak = 0  # Nueva aparición o ruptura en la racha
                persistencias.append(streak)
                last_idx = row['fecha_idx']
    
        df_top['predictions_persisting'] = persistencias


        return df_top

    def plot_persistencia_en_predicciones(self,id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction2', show_plot = False, return_plot = True ):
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


    def distribucion_tiempos_fin(self, id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction2'):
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

    def plot_distribucion_tiempos_fin(self, id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction2', show_plot = False, return_plot = True):
        '''
        '''
        df_tiempos_fin = self.distribucion_tiempos_fin(id_units_list = id_units_list, top_k = top_k ,
                                                       create_aux_table = create_aux_table, predictions_table = predictions_table)

        title = "Tiempo en que tarda en finalizar el top {0} de carpetas elegidas por el modelo {1}".format(top_k,self.model_group_id)
        fig = graficar_tiempos_fin_topk_hist_plotly(df_tiempos_fin,title = title, show_plot = False, return_plot = True)

        if show_plot:
            fig.show()

        if return_plot:
            return fig

    def distribucion_tiempos_existiendo(self, id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction2'):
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
        
        query_distribucion_tiempo_existiendo = '''
        with full_distribucion_existencia as (
        select 
        	ac.entity_id,
        	ac.as_of_date,
        	max(
        	    case 
        	        when e.tipo_evento = 'iniciada' 
        	        then extract(day from ac.as_of_date - e.date )::float / 30.44
        	        else null
        	    end
        	) as meses_existiendo
        from topk_specific_model as ac
        left join ontology.eventos as e
        on ac.entity_id = e.entity_id
        and e.date <= ac.as_of_date 
        group by ac.entity_id, ac.as_of_date
        )
        select 
        	DISTINCT entity_id, as_of_date, meses_existiendo
        from full_distribucion_existencia;
        '''
    
        # creando la conexion y la tabla temporal
        engine = create_engine("postgresql+psycopg2://")
        conexion = engine.connect()

        
        conexion.execute(text(query_results_for_specific_model))
        conexion.execute(text(query_topk_specific_model))
        
        # creación del df
        df_tiempos_existiendo = pd.read_sql(query_distribucion_tiempo_existiendo,conexion)
    
        conexion.close()    

        return df_tiempos_existiendo


    def plot_distribucion_tiempos_existiendo(self, id_units_list, top_k, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction2', show_plot = False, return_plot = True):
        '''
        '''
        df_tiempos_existiendo = self.distribucion_tiempos_existiendo(id_units_list = id_units_list, top_k = top_k ,
                                                       create_aux_table = create_aux_table, predictions_table = predictions_table)

        title = "Tiempo que llevan existiendo el top {0} de carpetas elegidas por el modelo {1}".format(top_k,self.model_group_id)
        fig = graficar_tiempos_fin_topk_hist_plotly(df_tiempos_existiendo,y_variable = 'meses_existiendo' ,
                                                    title = title, show_plot = False, return_plot = True)

        if show_plot:
            fig.show()

        if return_plot:
            return fig
        