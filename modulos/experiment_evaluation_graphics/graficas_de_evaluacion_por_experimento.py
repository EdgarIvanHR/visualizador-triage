import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from sqlalchemy import create_engine,  text, bindparam
from modulos.triage_modificado.audition.Auditioner import MyAuditioner
from triage.component.audition.pre_audition import PreAudition
from triage.component.audition.rules_maker import SimpleRuleMaker, RandomGroupRuleMaker, create_selection_grid
from collections import defaultdict
from modulos.triage_modificado.audition.plotting import plot_cats
from collections import defaultdict, Counter

from config.config_loader import CONFIG

from modulos.experiment_evaluation_graphics.experiment_plotter import plot_stacked_area, plot_best_models_heatmap, _graficar_performance_by_model_group






class ExperimentEvaluationPlotter:
    def __init__(self, experiment_hash, parameter, metric, subset_name = None ,traductor = None, *args, **kwargs):
        self.experiment_hash = experiment_hash
        self.subset_name = subset_name
        self.parameter = parameter
        self.metric = metric
        # self.units_str = "_".join([str(unit) for unit in sorted(id_units_list)])
        # self.traductor = traductor
        self.traductor = CONFIG['translator']
        self.auditioner  = None
        self.rules_dict = None
    
        self.evaluation_table = CONFIG['evaluation_table']

        self.role = CONFIG['data_base_role']

        # selecting the subset_hash of the experiment subset given the name of the subset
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
            where em.experiment_hash = '{experiment_hash}'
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
                self.subset_hash = pd.read_sql(query_subset_hash, conexion
                                )['subset_hash'].iloc[0]
        else:
            self.subset_hash = ''
        


    def evaluation_plot(self):
        '''
            Genera un fráfico de evaluación basado en los atributos de la clase
        '''
        
        query_evaluation = f'''
            select 
                model_group_id model_group,
                ev.model_id m_id,
                model_type as tipo,
                ev.evaluation_start_time::date eval_start_t,
                ev.evaluation_end_time::date eval_end_t,
                ev.stochastic_value preckstoch,
                mo.hyperparameters
            from
                {self.evaluation_table} as ev
                join
                triage_metadata.models as mo
                on ev.model_id = mo.model_id
                join triage_metadata.experiment_models em
                on em.model_hash = mo.model_hash
            where em.experiment_hash = '{self.experiment_hash}'
                and ev.parameter = '{self.parameter}'
                and ev.subset_hash = '{self.subset_hash}'
                and ev.metric = '{self.metric}'
            order by ev.model_id, eval_start_t asc;
        '''
        
        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            df_resultado = pd.read_sql_query(
                query_evaluation,
                conexion
            )

        nombre_experimento = self._traductor_experimento()
        nombre_parametro = self._traductor_parameter()
        metric = self.metric[:-1].upper()

        # Limpiamos los nombres de los algoritmos
        df_resultado['tipo'] = df_resultado['tipo'].apply(lambda x : x.split('.')[-1] )
        
        title = (
            f'{metric} sobre el top {self.parameter}<br>'
            f'Experimento {nombre_experimento}'
            f'{f" en subset {self.subset_name}" if self.subset_name else ""}'
        )

        fig = _graficar_performance_by_model_group(df_resultado, title, metric.lower(), self.parameter)
            
        return fig
    
    def _traductor_experimento(self):
        '''
            Traduce el hash del experimento 
        '''
        if not self.traductor:
            traductor = {'5f2b752fb3c432a45115abb4614bc081':'6 MESES', 'f36d19a0f80ea6981eb36f92193a0ec1': '4 MESES', '620cc2c079849421afe3e5ea18bef096': '3 MESES', '9ade8a49632267906088974560c7d633':'6 MESES solo UID',
                        '83995c719132e1d4a67edb361309f4d6':'6 MESES FULL FEATURES'}
        else:
            traductor = self.traductor
            
        return traductor[self.experiment_hash]

    
    def _traductor_parameter(self):
        ''' 
            Traduce un parameter de triages. Si es 300_abs, entonces la traducción es : top 300
            Si es 10_pc, entonces se traduce como: top 10%
        '''
        cantidad = self.parameter.split('_')[0]
        if 'abs' in self.parameter:
            return 'top {0}'.format(cantidad)
        if 'pct' in self.parameter:
            return 'top {0}%'.format(cantidad)

    def _evaluation_exists(self):
        '''
        Devuelve True si la evaluación para el experimento existe
        '''
        query = text('''
            SELECT EXISTS (
                SELECT 1
                FROM public.new_evaluation  
                WHERE evaluated_units = :units
                AND experiment_hash = :exp_hash
                AND parameter = :param
            ) AS evaluation_already_exists;
        ''')
        
        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            df_resultado = pd.read_sql_query(
                query,
                conexion,
                params={"units": self.units_str, "exp_hash": self.experiment_hash, "param": self.parameter}
            )
        return df_resultado['evaluation_already_exists'].iloc[0]


    def audition_plot(self, max_from_best = 1.0, threshold_value = 0.0):
        best_dist_table = 'audition_best_dist_' + self.experiment_hash
        role = self.role
        
        engine = create_engine("postgresql+psycopg2://")
        # Eliminar la tabla si existe
        with engine.connect() as connection:
            # 1️⃣ Verificar si la tabla existe
            exists_query = text(f"""
                SELECT count(1)
                FROM pg_tables
                WHERE schemaname = 'public' AND tablename = :table_name
            """)
            result = connection.execute(exists_query, {"table_name": best_dist_table}).scalar()
        
            if result == 0:
                # 2️⃣ Si no existe: crear, asignar owner y otorgar permisos
                create_query = f"""
                    CREATE TABLE public.{best_dist_table} (
                        model_group_id                 INTEGER,
                        train_end_time                 TIMESTAMP WITHOUT TIME ZONE,
                        metric                         TEXT,
                        parameter                      TEXT,
                        raw_value                      DOUBLE PRECISION,
                        best_case                      DOUBLE PRECISION,
                        dist_from_best_case            DOUBLE PRECISION,
                        raw_value_next_time            DOUBLE PRECISION,
                        dist_from_best_case_next_time  DOUBLE PRECISION
                    );
        
                    ALTER TABLE public.{best_dist_table} OWNER TO {role};
                    GRANT SELECT, INSERT, UPDATE, DELETE, REFERENCES, TRIGGER
                    ON public.{best_dist_table} TO PUBLIC;
                """
                connection.execute(text(create_query))
                print(f"✅ Tabla '{best_dist_table}' creada y asignada al rol '{role}'.")
            else:
                print(f"ℹ️ La tabla '{best_dist_table}' ya existe, no se recrea.")
        
            # 3️⃣ Limpiar contenido (esto sí puede hacerlo cualquiera con permiso DELETE)
            delete_query = text(f"DELETE FROM public.{best_dist_table};")
            connection.execute(delete_query)
            print(f"🧹 Contenido de '{best_dist_table}' eliminado correctamente.")
            
        pre_aud = PreAudition(
            engine, 
            baseline_model_types=[
                'sklearn.dummy.DummyClassifier'
            ]
        )
        
        # select model groups by experiment hash id
        model_groups = pre_aud.get_model_groups_from_experiment(self.experiment_hash)
        
        # Note that this will find train_end_times associated with the model groups defined above
        
        # The "after" parameter is optional
        end_times = pre_aud.get_train_end_times(after='2001-01-01')
        
        self.auditioner = MyAuditioner(
            db_engine = engine,
            model_group_ids = model_groups['model_groups'],
            train_end_times = end_times,
            initial_metric_filters = [{'metric': self.metric, 'parameter': self.parameter, 
                                       'max_from_best': max_from_best, 'threshold_value': threshold_value}],
            distance_table = best_dist_table,
            # baseline_model_group_ids = model_groups['baseline_model_groups'], # optional
            subset = self.subset_hash,
            evaluation_table = self.evaluation_table,
            delete_distance_table = False,
            create_distance_table = False
        )
        
        [fig1,fig2 ] = self.auditioner.plot_model_groups()
        return [fig1,fig2]

    def rules(self, rule_dict):
        '''
        '''
            
        # best_dist_table = 'audition_best_dist_' + self.experiment_hash
        
        # engine = create_engine("postgresql+psycopg2://")
        # # Eliminar la tabla si existe
        # with engine.connect() as connection:
        #     connection.execute(text(f"DROP TABLE IF EXISTS {best_dist_table};"))
            
        # pre_aud = PreAudition(
        #     engine, 
        #     baseline_model_types=[
        #         'sklearn.dummy.DummyClassifier'
        #     ]
        # )
        
        # # select model groups by experiment hash id
        # model_groups = pre_aud.get_model_groups_from_experiment(self.experiment_hash)
        
        # # Note that this will find train_end_times associated with the model groups defined above
        
        # # The "after" parameter is optional
        # end_times = pre_aud.get_train_end_times(after='2001-01-01')
        
        # aud = MyAuditioner(
        #     db_engine = engine,
        #     model_group_ids = model_groups['model_groups'],
        #     train_end_times = end_times,
        #     initial_metric_filters = [{'metric': self.metric, 'parameter': self.parameter, 
        #                                'max_from_best': max_from_best, 'threshold_value': threshold_value}],
        #     distance_table = best_dist_table,
        #     baseline_model_group_ids = model_groups['baseline_model_groups'], # optional
        #     subset = self.units_str
        # )


        # Reglas para seleccionar los mejores modelos
        Rule1 = SimpleRuleMaker()
        n_rules = 0
        best_n = rule_dict['top_n']
        if rule_dict['best_avg_value'] is True:
            # if we care about the average performance across all test sets
            Rule1.add_rule_best_average_value(metric=self.metric, parameter= self.parameter , n=best_n)
            n_rules = n_rules + 1
            
        if rule_dict['best_avg_rw']['weight1'] and rule_dict['best_avg_rw']['decay']:
        # If we care about performance across all test sets, but think recent performance is more important
            Rule1.add_rule_best_avg_recency_weight(metric= self.metric , parameter= self.parameter, 
                                                   curr_weight= rule_dict['best_avg_rw']['weight1'] ,
                                                   decay_type=rule_dict['best_avg_rw']['decay'], n=best_n)
            n_rules = n_rules + 1
            
        if rule_dict['lowest_metric_var'] is True:
            # If we only care about stability (regardless of performance)
            Rule1.add_rule_lowest_metric_variance(metric=self.metric, parameter=self.parameter, n=best_n)
            n_rules = n_rules + 1
            
        if rule_dict['most_freq_best_dist'] is True:
            # If we care about how frequently the model is within a given distance from the best-performing one
            Rule1.add_rule_most_frequent_best_dist(metric=self.metric, parameter=self.parameter, dist_from_best_case=[0.05], n=best_n)
            n_rules = n_rules + 1
        
        seln_rules = create_selection_grid(Rule1)

        self.auditioner.register_selection_rule_grid(seln_rules, plot=False)
        self.rules_dict = rule_dict
        
        return pd.DataFrame(self.auditioner.selection_rule_model_group_ids)

    def plot_rules(self,  rule_dict, show_plot = False, return_plot = True):
        '''
        '''

        df_rules = self.rules(rule_dict)
        title = 'Mejores modelos basado en las reglas proporcionadas'
        fig = plot_best_models_heatmap(df_rules, title, show_plot = False, return_plot = True)

        if show_plot:
            fig.show()
        if return_plot:
            return fig

    def evaluation_size_and_positive_labels(self):
        '''
        '''
        query_evaluation_size = text('''
        with parameter_evaluation as (
            select
                e."parameter" 
            from {eval_table} e
            join triage_metadata.models m 
            on m.model_id = e.model_id 
            join triage_metadata.experiment_models em 
            on m.model_hash  = em.model_hash 
            where em.experiment_hash = '{exp_hash}'
            and e.subset_hash  = '{subset_hash}'
            limit 1
        )
        select
        	distinct e.evaluation_start_time, e.num_labeled_examples , e.num_positive_labels 
        from {eval_table} e 
        join triage_metadata.models m 
        on m.model_id = e.model_id 
        join triage_metadata.experiment_models em 
        on m.model_hash  = em.model_hash 
        join parameter_evaluation as pe
        on pe."parameter" = e."parameter"
        where em.experiment_hash = '{exp_hash}'
        and e.subset_hash  = '{subset_hash}';
        '''.format(eval_table = self.evaluation_table, exp_hash = self.experiment_hash, subset_hash = self.subset_hash))

        engine = create_engine("postgresql+psycopg2://")
        df_evaluation_size = pd.read_sql(query_evaluation_size,engine)

        return df_evaluation_size
    
    def plot_evaluation_size_and_positive_labels(self, show_plot = False, return_plot = True): 
        """
        """
        df_evaluation_size = self.evaluation_size_and_positive_labels()
        title = "Tamaño del conjunto de entrenamiento y de etiquetas positivas "
        
        fig = plot_stacked_area(df_evaluation_size, title, show_plot = False, return_plot = True)
        
        if show_plot:
            fig.show()
        if return_plot:
            return fig

    def regret_analysis(self):
        '''
        Se sigue la misma lógica del  método auditioner.plot_selection_rules para obtener el df del regret analysis
        A ese df, se le pegan los resultados de las reglas que se me ocurrieron.
        Esta lógica falla si hay varias métrics, por lo que el for tampoco es necesario, pero lo dejo. El código no falla, pero solo se
        queda con el resultado de la última metric.
        '''
        for metric_definition in self.auditioner.metrics:
            common_kwargs = dict(
                bound_selection_rules=self.auditioner.selection_rules,
                regret_metric=metric_definition["metric"],
                regret_parameter=metric_definition["parameter"],
                model_group_ids=self.auditioner.thresholded_model_group_ids,
                train_end_times=self.auditioner.train_end_times[:-1],
                # We can't calculate regrets for the most recent train end time,
                # so don't send that in. Assumes that the train_end_times
                # are sorted in the constructor
            )
            # self.auditioner.selection_rule_plotter.plot_all_selection_rules(**common_kwargs)

            df = self.auditioner.selection_rule_performance_plotter.generate_plot_data(
                **common_kwargs
            )

            df_rule_consens = self.results_for_consensus_rule(selection_rules = self.auditioner.selection_rules,
                                                         model_group_ids = self.auditioner.thresholded_model_group_ids, 
                                                         train_end_times = self.auditioner.train_end_times[:-1],
                                                         metric_definition = metric_definition,
                                                         top_n = self.rules_dict['top_n']
                                                        )


            return pd.concat([df,df_rule_consens])
            # self.auditioner.selection_rule_performance_plotter.regret_plot_from_dataframe(
            #     metric=metric_definition["metric"],
            #     parameter=metric_definition["parameter"],
            #     df=df,
            # )
            # self.auditioner.selection_rule_performance_plotter.raw_next_time_plot_from_dataframe(
            #     metric=metric_definition["metric"],
            #     parameter=metric_definition["parameter"],
            #     df=df,
            # )

            # key = metric_definition["metric"] + metric_definition["parameter"]
            # self.auditioner.results_for_rule[key] = df

#-----------------------------------------------------------------------------------------------------------------------------------
#---------------------------------------------------------MIS REGLAS-----------------------------------------------------------------
#-----------------------------------------------------------------------------------------------------------------------------------

    def results_for_consensus_rule(
        self,
        selection_rules,
        model_group_ids,
        train_end_times,
        metric_definition,
        top_n=3
    ):  
        df = self.auditioner.distance_from_best_table.as_dataframe(model_group_ids)
        results = []

        for train_end_time in train_end_times:
            model_positions = defaultdict(list)

            for rule in selection_rules:
                top_model_group_ids = self.auditioner.selection_rule_picker.model_group_from_rule(
                    bound_selection_rule=rule,
                    model_group_ids=model_group_ids,
                    train_end_time=train_end_time,
                )[:top_n]

                for pos, mgid in enumerate(top_model_group_ids, start=1):
                    model_positions[mgid].append(pos)

            count = Counter({mgid: len(pos) for mgid, pos in model_positions.items()})
            max_votes = max(count.values())
            candidates = [mgid for mgid, c in count.items() if c == max_votes]

            best_model_group_id = min(
                candidates,
                key=lambda mgid: sum(model_positions[mgid]) / len(model_positions[mgid])
            )

            row = df[
                (df["model_group_id"] == best_model_group_id)
                & (df["train_end_time"] == train_end_time)
                & (df["metric"] == metric_definition["metric"])
                & (df["parameter"] == metric_definition["parameter"])
            ]
            assert len(row) == 1
            row_dict = row.squeeze().to_dict()

            results.append({
                "train_end_time": row_dict["train_end_time"],
                "regret": row_dict["dist_from_best_case_next_time"],
                "selection_rule": f"consensus_top{top_n}",
                "raw_value_next_time": row_dict["raw_value_next_time"],
                "model_group_id": row_dict["model_group_id"],
            })

        return pd.DataFrame(results)



#-----------------------------------------------------------------------------------------------------------------------------------
#---------------------------------------------------------GRAFICAR REGRERT ANALYSIS-----------------------------------------------------------
#-----------------------------------------------------------------------------------------------------------------------------------

    def plot_regret_analysis(self):
        '''
        Se sigue la misma lógica para graficar el df de regret que en el método selection_rule_performance.regret_plot_from_dataframe
        solo cambiamos que se grafique con mi función plot_cats
        '''
        for metric_definition in self.auditioner.metrics:
            metric = metric_definition['metric']
            parameter = metric_definition['parameter']
        path_to_save = None
        
        cat_col = "selection_rule"
        plt_title = "Regret for {} {} over time".format(metric, parameter)
        df_regret_analysis = self.regret_analysis()
        fig = plot_cats(
            frame=df_regret_analysis,
            x_col="train_end_time",
            y_col="regret",
            cat_col=cat_col,
            grp_col="selection_rule",
            title=plt_title,
            x_label="train end time",
            y_label="regret in {}".format(metric),
            y_lim = (0,max(df_regret_analysis['regret'])),
            x_lim=(df_regret_analysis["train_end_time"].min(), df_regret_analysis["train_end_time"].max()),
            path_to_save=path_to_save,
            alpha=1.0,
            # **plt_format_args,
        )

        return fig




        
        