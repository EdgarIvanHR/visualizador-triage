from modulos.triage_modificado.post_modeling.MyBase import SingleModelAnalyzer
from sqlalchemy import create_engine,  text, bindparam
import pandas as pd
from modulos.table_generator.carga_de_datos import DataLoader as dl
import numpy as np
from modulos.triage_modificado.post_modeling import crosstabs as crosst


from modulos.models_evaluation_graphics.model_group_graph_functions import(
plot_precision_recall,
plot_scores_plotly,
plot_crosstab_table_plotly,
plot_feature_importance_barplot_go
)


from config.config_loader import CONFIG


class SingleModelGraphics:
    def __init__(self,model_id):
        self.model_id = model_id
        self.prediction_table = CONFIG['prediction_table']
        self.s3_path = CONFIG['S3_path']
        self.evaluation_table = CONFIG['evaluation_table']
        
        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            query_evaluation_start_time = f'''
                    SELECT min(as_of_date) as evaluation_start_time FROM {self.prediction_table}
                    where model_id = {self.model_id}
                '''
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
            
    
    def scores_for_specific_model_over_specific_units(self, top_n = None):
        '''
            Regresa un df con los scores y labels del modelo sobre el conjunto de carpetas en las id_units_list.
            IMPORTANTE: Si las tablas de public no tienen la información del experimento y unidades requeridas, antes
            de generar los scores, se actualizan estas tablas de public
        '''
        # actualizar las tablas -- y -- de public 
            
        # los scores y labels
        engine = create_engine("postgresql+psycopg2://")

        where_clause = f'WHERE model_id = {self.model_id}'

        if top_n:
            where_clause += f''' AND rank_abs_no_ties <= {top_n}'''    
        
        with engine.begin() as conexion:
            query_scores = text('''
                SELECT score, label_value
                FROM {pred_table} 
                {wh_clause}
            '''.format(pred_table = self.prediction_table, wh_clause = where_clause))
    
            df_scores = pd.read_sql(query_scores, conexion)
            
        return df_scores
    
    def plot_scores_for_specific_model_over_specific_units(self, top_n = None, title='', show_plot = False, return_plot = True):
        '''
            Plot de los scores del modelo sobre las unidades en id_units_list. 
            OJO. Este plot tiene la capacidad de cambiar las tablas en public en caso de requerirlo
        '''
        df_scores = self.scores_for_specific_model_over_specific_units(top_n)
        title = "Scores del modelo {0} ({1})".format(str(self.model_id), self.evaluation_start_time.date())
        
        fig = plot_scores_plotly(df_scores,title, show_plot = False, return_plot = True)
        
        if show_plot:
            fig.show()
        if return_plot:
            return fig
        

    def crosstab_for_specific_model_over_specific_units(self,rank_column = 'rank_abs_no_ties', rank_threshold = 300, create_aux_table = True, predictions_table = 'public.auxiliar_temporal_prediction2'):
        '''
            IMPORTANTE : si create_aux_table  = False, entonces el usuario se debe de asegurar manualmente que el contenido de 
            la tabla public.auxiliar_temporal_prediction es adecuado para el cross tab que desea.
        '''

        db_conn  = create_engine("postgresql+psycopg2://")
        
        args = {'db_engine': db_conn, 'project_path': self.s3_path,
        'threshold' : rank_threshold, 'threshold_type' : rank_column,
        'push_to_db': False, 'model_id' : self.model_id}
        df_crosstab = crosst.run_crosstabs_from_matrix(**args)

        return df_crosstab
    
    
    def plot_crosstabs_for_specific_model_over_specific_units(self,rank_column = 'rank_abs_no_ties', rank_threshold = 100,title = '', show_plot = False, return_plot = True):
        '''
        '''
        df_crosstab = self.crosstab_for_specific_model_over_specific_units(rank_column, rank_threshold )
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


    def rayid_curve(self, subset_hash = None, top_k = 3000):
        '''
        '''
        query_rayid_curve = text(f'''
            SELECT
                model_id, 
                parameter,
                metric,
                avg(stochastic_value) as stochastic_value,
                avg(num_labeled_examples) as num_labeled_examples,
                avg(num_labeled_above_threshold) as num_labeled_above_threshold
            FROM {self.evaluation_table} 
            --WHERE parameter ILIKE '%abs%'
            --WHERE parameter ILIKE '%pct%'
            --AND CAST( split_part(parameter, '_', 1) AS INTEGER) <= {top_k}
            --AND model_id = {self.model_id}
            WHERE model_id = {self.model_id}
            AND subset_hash = '{subset_hash}'
            GROUP BY model_id, parameter, metric;
        ''')
        
        engine = create_engine("postgresql+psycopg2://")
        
        with engine.begin() as conexion:
            df_evaluation = pd.read_sql(query_rayid_curve, conexion)

        return df_evaluation

    def plot_rayid_curve(self,subset_name  = None, top_k = 50000, show_plot = False , return_plot = True):
        '''
        '''

        if subset_name:
            query_subset_hash = f'''
            with 
            subset_hashes as (
            select 
                distinct e.subset_hash
            from {self.evaluation_table} e
            join triage_metadata.models m
            on m.model_id = e.model_id
            join triage_metadata.experiment_models em
            on em.model_hash = m.model_hash
            where em.experiment_hash = '{self.experiment_hash}'
            )
            select 
                s.subset_hash
            from triage_metadata.subsets s
            join subset_hashes sh
            on s.subset_hash = sh.subset_hash
            where config->>'name' = '{subset_name}'
            '''
            engine = create_engine("postgresql+psycopg2://")
            with engine.begin() as conexion:
                subset_hash = pd.read_sql(query_subset_hash, conexion
                                )['subset_hash'].iloc[0]
        else:
            subset_hash = ''
        
        df_raid_curve = self.rayid_curve(subset_hash , top_k)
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
        
    
    