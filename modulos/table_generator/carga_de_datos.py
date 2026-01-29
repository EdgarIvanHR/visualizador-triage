import pandas as pd
from sqlalchemy import create_engine,  text, bindparam
from modulos.table_generator.querys_for_evaluation import (
    query_evaluation_datos_por_percentil,
    query_shuffle,
    query_acummulated_shuffles,
    query_union_of_random_shuffles,
    query_for_special_shuffles,
    query_results_for_random_shuffle,
    query_results_for_special_suffles,
    query_add_evaluations
)


# Clase para cargar los datos de un experimento que son necesarios para generar: gráficas de evaluación, auditoría, post modeling, ...

class DataLoader:
    def __init__(self, experiment_hash, *args, **kwargs):
        self.experiment_hash = experiment_hash

    def predictions_from_single_unit(self,id_unit):
        '''
            Reduce la tabla de test_results.predictions a las predicciones de carpetas que únicamente se encuentren en
            la lista id_unit_list. Guarda los resultados en la tabla custom_evaluation.results_from_unit_and_finalization_info
        '''
        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            query_existe_tabla_registro = '''
            SELECT EXISTS (
              SELECT 1
              FROM information_schema.tables
              WHERE table_schema = 'custom_evaluation'
                AND table_name = 'actual_results_table'
            ) AS tabla_existe; '''
            existe_tabla_registro = pd.read_sql(query_existe_tabla_registro,conexion).iloc[0,0]
            # print(existe_tabla_registro)
            if existe_tabla_registro:
                
                query_tabla_registro = 'select * from custom_evaluation.actual_results_table;'
                tabla_registro = pd.read_sql(query_tabla_registro,conexion)

                if ((self.experiment_hash, id_unit) in set(zip(tabla_registro['experiment_hash'], tabla_registro['id_unit']))):

                    print("Las predicciones de los modelos del experimento {0} sobre la unidad {1} ya se encuentran en la tabla pubilic.results_with_unit_and_finalization_info ".format(self.experiment_hash, id_unit))
                    return 
                else:
                    query_experiment_hash_of_current_experiment= '''
                        select em.experiment_hash 
                        from ( select * from custom_evaluation.resultados_predicciones limit 1) as p
                        inner join triage_metadata.models as m
                        on m.model_id = p.model_id
                        inner join triage_metadata.experiment_models as em 
                        on em.model_hash = m.model_hash
                        limit 1;
                    '''
                    df_resultado_exp_hash = pd.read_sql(query_experiment_hash_of_current_experiment,conexion)
                    current_exp_hash = df_resultado_exp_hash['experiment_hash'].iloc[0] if not df_resultado_exp_hash.empty else None
                    
                    if self.experiment_hash == current_exp_hash and current_exp_hash is not None:
                        print("La tabla custom_evaluation.resultados_predicciones ya tiene las predicciones del experimento {0}, por lo que no se actualiza".format(self.experiment_hash))
                    else:
                        print("Actualizando custom_evaluation.resultados_predicciones con las predicciones del experimento {0}".format(self.experiment_hash))
                        # self._create_predictions_for_specific_experimet()
                    print('Se agregan las predicciones del experimento {} sobre la unidad {}  en la tabla custom_evaluation.results_with_unit_and_finalization_info'.format(self.experiment_hash, id_unit))
                    self._add_predictions_for_specific_units([id_unit])

                    print("Tabla de registros acutalizada ")
                    query_insert = """
                    INSERT INTO custom_evaluation.actual_results_table (experiment_hash, id_unit)
                    VALUES (:hash, :unit);
                    """
                    
                    conexion.execute(
                        text(query_insert),
                        {
                            "hash": self.experiment_hash,
                            "unit": id_unit 
                        }
                    )

            

    def predictions_from_specific_units(self,id_unit_list):
        '''
        '''
        for unit in id_unit_list:
            self.predictions_from_single_unit(unit)
        


    def _create_predictions_for_specific_experimet(self):
        '''
        '''
        engine = create_engine("postgresql+psycopg2://")
        # crear la tabla de resultados
        with engine.begin() as conexion:
            print("creando custom_evaluation.resultados_predicciones")
            query_resultados_predicciones = '''
            DROP TABLE IF EXISTS custom_evaluation.resultados_predicciones; 
            create table custom_evaluation.resultados_predicciones as
            with models as (
            	select 
            		m.model_id
            	from triage_metadata.models m
            	join triage_metadata.experiment_models  as em
            	on em.model_hash = m.model_hash
            	where em.experiment_hash = '{0}'
            )
            select
                p.as_of_date,
                p.model_id,
                p.entity_id,
                p.label_value,
                p.score,
                p.rank_abs_no_ties,
                p.rank_abs_with_ties,
                p.rank_pct_no_ties,
                p.rank_pct_with_ties,
                p.matrix_uuid
            from test_results.predictions p 
            inner join  models m
            on m.model_id = p.model_id;
            '''.format(self.experiment_hash)
            
            conexion.execute(text(query_resultados_predicciones))
    
    def _add_predictions_for_specific_units(self,id_units_list):
        '''
            Crea la tabla custom_evaluation.results_with_unit_and_finalization_info que contiene las predicciones del subconjunto de carpetas
            que pertenece a las unidades dadas en id_units_list. Además de las predicciones, labesl, scores, etcétera, también genera información
            de a qué unidades se mueven las carpetas y por qué criterio están finalizando.
        '''
        engine = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            print('Añadiendo predicciones del experimento {0} sobre las carpetas de la unidad {1} a custom_evaluation.results_from_unit_and_finalization_info'.format(self.experiment_hash, id_units_list))
            query_results_with_unit_and_finalization_info = '''
            DROP TABLE IF EXISTS expanded_events;
            create temp table expanded_events as with
            unique_aod_and_entities as ( 
                select 
                    entity_id,
                    as_of_date
                from custom_evaluation.resultados_predicciones	
                group by entity_id, as_of_date
            ),
            expanded_results_to_events as (
                        select 
                            u.*,
                            e."date",   
                            e.id_unit,
                            event_id
                        from unique_aod_and_entities as u
                        inner join ontology.eventos e 
                        on u.entity_id =  e.entity_id
                        and e."date" <= u.as_of_date 
                        -- where e.id_unit IN(64, 32)
                        --where e.id_unit is not null
            )
            select * from expanded_results_to_events;
            
            create index idx_expanded_events_entities_aod
            ON expanded_events (as_of_date,entity_id);
            
            
            
            
            DROP TABLE IF exists ranked_events_with_unit;
            create temp table ranked_events_with_unit as with
            ranked_events AS (
                SELECT 
                    as_of_date,
                    entity_id,
                    id_unit,
                    ROW_NUMBER() OVER (PARTITION BY as_of_date, entity_id ORDER BY event_id DESC) AS rn
                FROM expanded_events
            )
            select * from ranked_events;
            
            create index idx_ranked_events_with_unit_entities_aod
            ON ranked_events_with_unit (as_of_date,entity_id);
            
            
            
            
            
            DROP TABLE IF exists entities_from_specific_units;
            create temp table entities_from_specific_units as with 
            all_entities_with_comes_from as (
                SELECT 
                    as_of_date,
                    entity_id,
                    MAX(CASE WHEN rn = 1 THEN id_unit ELSE 0 END) AS comes_from
                FROM ranked_events_with_unit
                GROUP BY as_of_date, entity_id
            )
            select * from all_entities_with_comes_from where comes_from = ANY(:units);
            
            
            create index idx_entities_from_specific_units_entities_aod
            ON entities_from_specific_units (as_of_date,entity_id);
            
            
            -- tabla con los resultados de los experimentos solo para la(s) unidad(es)
            -- de interés
            DROP TABLE IF exists custom_evaluation.results_with_unit;
            create table custom_evaluation.results_with_unit as 
            select 
                r.*,
                e.comes_from
            from custom_evaluation.resultados_predicciones as r
            -- importante que en este caso sea inner, porque así imitimos los
            -- resultados de otras unidades que no sean la que nos interesa
            inner join entities_from_specific_units as e
            on r.entity_id = e.entity_id
            and r.as_of_date = e.as_of_date;
            
            
            -- Agregamos información de a dónde van las carpetas (viendo los eventos de los siguientes seis meses)
            -- y el estado de la investigación que finaliza la carpeta, en caso de que exita evento de
            -- finalización en los sohuientes 6 meses.
               
            DROP TABLE IF EXISTS results_with_finalization_info;
            create temp table results_with_finalization_info as with
            expanded_top_k_after_aod as (
                select 
                    tkr.*,
                    e."date",   
                    e.id_unit,
                    event_id
                from custom_evaluation.results_with_unit as tkr
                left join ontology.eventos e 
                on tkr.entity_id =  e.entity_id
                and tkr.as_of_date < e."date" 
                -- where e.id_unit IN(64, 32)
                where e.id_unit is not null
                and e."date" <= tkr.as_of_date + INTERVAL '6 months'
            ),
            expanded_top_k_actual_unit_to_after_aod AS(
                select
                    e.*,
                     CASE 
                        WHEN e2.id_unit IS NULL AND e2.model_id IS NULL 
                        THEN -1  -- sin cambio de unidad
                        ELSE e2.id_unit 
                    END as unit_after_aod,
                    e2.event_id 
                from custom_evaluation.results_with_unit as e
                left join expanded_top_k_after_aod as e2
                on e.as_of_date = e2.as_of_date
                and e.model_id = e2.model_id
                and e.entity_id = e2.entity_id
                and e.comes_from != e2.id_unit
            ),
            ranked_units_after_aod as (
                SELECT 
                    as_of_date,
                    entity_id,
                    model_id,
                    comes_from,
                    label_value,
                    score,
                    unit_after_aod,
                    ROW_NUMBER() OVER (PARTITION BY as_of_date, entity_id, model_id ORDER BY event_id asc) AS rn
                FROM expanded_top_k_actual_unit_to_after_aod
            ),
            top_k_with_units_info as ( 
                SELECT 
                    as_of_date,
                    entity_id,
                    model_id,
                    MAX(CASE WHEN rn = 1 THEN unit_after_aod ELSE 0 END) AS goes_to,
                    max(comes_from) as comes_from,
                    AVG(label_value) AS label_value,
                    avg(score) as score
                FROM ranked_units_after_aod
                GROUP BY as_of_date, entity_id, model_id
            ),
            expanded_top_k_after_aod_full as (
                select 
                    tkr.*,
                    e.research_status_id,
                    ROW_NUMBER() OVER (PARTITION BY e.entity_id, model_id ORDER BY e.event_id asc) AS rn_fin
                from top_k_with_units_info as tkr
                left join ontology.eventos e 
                on tkr.entity_id =  e.entity_id
                and tkr.as_of_date < e."date" 
                -- where e.id_unit IN(64, 32)
                and e."date" <= tkr.as_of_date + INTERVAL '6 months'
                and e.tipo_evento = 'finalizada'
            ),
            top_k_with_unit_info_and_end_info as ( 
                select 
                    as_of_date,
                    entity_id,
                    model_id,
                    max(comes_from) as comes_from,
                    MAX(goes_to) AS goes_to,
                    AVG(label_value) AS label_value,
                    avg(score) as score,
                    max(case 
                            when rn_fin = 1 and research_status_id is not null then research_status_id
                            else -1
                        end) as otra_finalizacion
                    --sum(case when tipo_evento = 'finalizada' then 1 else 0 end) as total_otras_finalizaciones
                from expanded_top_k_after_aod_full as e
                group by as_of_date, entity_id, model_id
            )
            select 
                t.*,
                case    when  t.goes_to = -1 
                        then 0 
                        else 1 
                end as unit_change
            from top_k_with_unit_info_and_end_info as t ;
            

            INSERT INTO custom_evaluation.results_from_unit_and_finalization_info (
                as_of_date,
                model_id,
                entity_id,
                label_value,
                score,
                comes_from,
                goes_to,
                otra_finalizacion
            )
            SELECT 
                as_of_date,
                model_id,
                entity_id,
                label_value,
                score,
                comes_from,
                goes_to,
                otra_finalizacion
            FROM 
                results_with_finalization_info;'''
            
            conexion.execute(text(query_results_with_unit_and_finalization_info),{"units": id_units_list})
        



    
    def evaluations_for_specific_units(self,id_units_list,abs_list = [300,1000,2000], pct_list = [i/10 for i in range(1,11)]):
        '''
            Genera entradas nuevas en la tabla custom_evaluation.new_evaluation con las evaluaciones de los modelos
            para los cortes indicados por abs_list y pct_list. 
            Por defecto abs_list = [300,1000,2000] y pct_list = [.1,.2,..,1].
            Hay que tener en cuenta que si el experimen_hash es diferente al que se encuenra en custom_evaluation.actual_results_table o 
            si la lista id_units_list para generar la etiqueta es diferente, entonces estas dos tablas serán generadas antes de 
            realizar la nueva evaluación. Por el contrario, si todo coincide con el contenido de actual_results_table, entonces
            solo se generarán las evaluaciones que no se encuentren ya en la tabla new_evaluation
        '''

        # engine = create_engine("postgresql+psycopg2://")
        # with engine.begin() as conexion:
        #     query_tabla_registro = 'select * from custom_evaluation.actual_results_table limit 1;'
        #     tabla_registro = pd.read_sql(query_tabla_registro,conexion)
        #     fila = tabla_registro.iloc[0]
            
        # if self.experiment_hash == fila['experiment_hash'] and set(id_units_list) == set(fila['id_units_list']):
        #     print("No se requiere generar la tabla custom_evaluation.results_from_unit_and_finalization_info, pasando a la evaluación ....")
        # else:
        #      # creamos la tabla de predicciones para las unidades específicas, en caso de no existir
        #     self.predictions_from_specific_units(id_units_list)
        self.predictions_from_specific_units(id_units_list)

        # engine = create_engine("postgresql+psycopg2://")
        # with engine.begin() as conexion:
            # query_tabla_registro = 'select * from custom_evaluation.actual_results_table limit 1;'
            # tabla_registro = pd.read_sql(query_tabla_registro,conexion)
            # fila = tabla_registro.iloc[0]

            # if self.experiment_hash == fila['experiment_hash'] and sorted(id_units_list) == sorted(fila['id_units_list']):
            #     query_current_evaluations = '''
            #     with
            #     parameters as (
            #     	select distinct(e.parameter) as parameter from custom_evaluation.new_evaluation e
            #     )
            #     select 
            #     	distinct 
            #     	cast((REGEXP_MATCHES(p.parameter, '([^_]+)_([^_]+)'))[1] as integer) AS value,
            #       cast((REGEXP_MATCHES(p.parameter, '([^_]+)_([^_]+)'))[2] as text) AS type
            #     from parameters as p;'''
            #     current_evaluations = pd.read_sql(query_current_evaluations,conexion)
            #     new_abs_list = list(set(abs_list) - set(current_evaluations.query(' type == "abs" ')['value'])) 
            #     new_pct_list = list(set(pc_list) - set(current_evaluations.query(' type == "pct" ')['value']) )
            # else:
            #     new_abs_list = abs_list
            #     new_pct_list = pct_list
            #     query_truncar_evaluations = ''' 
            #     truncate table if exists custom_evaluation.new_evaluation;'''
            #     conexion.execute(text(query_truncar_evaluations))
            # if new_abs_list:
            #     self._evaluations_abs(new_abs_list)
            # if new_pct_list:
            #     print()
            #     self._evaluations_pct(new_pct_list) 
            # query_truncar_evaluations = ''' 
            # drop table if exists custom_evaluation.new_evaluation;'''
            # conexion.execute(text(query_truncar_evaluations))
        print('generando las evaluaciones ABS')
        self._add_evaluations(abs_list,'abs', id_units_list)
        print('generando las evaluaciones PCT')
        self._add_evaluations(pct_list,'pct', id_units_list) 

            
        
    def _add_evaluations(self, parameter_value_list, parameter,id_units_list):
        '''
        Genera las evaluaciones (basándose en la tabla custom_evaluation.results_from_unit_and_finalization_info) teninendo
        en cuenta los cortes dados por la lista pct_list.
        '''
        evaluated_units_str = "_".join([str(unit) for unit in sorted(id_units_list)])
        parameter_value_list_to_process = self._evaluationes_faltanes(parameter_value_list, parameter, evaluated_units_str)
        if not parameter_value_list_to_process:
            print('La evaluación ya existe para el experimento {0} , subset {1} y parametros especificados '.format(self.experiment_hash,id_units_list))
        else:
            # Se crea la evaluación para el experiemnto y id_units_list especificadas
            print('Generando evaluacion para el experimento {0} y subset {1}, con parametros {2} y  {3} ... '.format(self.experiment_hash,id_units_list,parameter_value_list_to_process, parameter ))
            # creamos la tabla custom_evaluation.auxiliar_temporal_prediction; con los modelos del experimento y las carpetas en las unidades id_unit_lit
            self.create_auxiliar_table(id_units_list)
            
            engine = create_engine("postgresql+psycopg2://")
            
            with engine.begin() as conexion:

                # creamos tabla temporal jalando solo las predicciones pariculares de id_units_list
                # query_subset_units = text('''
                # create temp table sub_table_results_for_units as
                # SELECT * 
                # FROM custom_evaluation.results_from_unit_and_finalization_info 
                # WHERE comes_from IN :units_list;
                # ''').bindparams(bindparam("units_list", expanding=True))
                
                # conexion.execute(query_subset_units, {"units_list": id_units_list})
                
                # Creamos una tabla temporal que contenga los pct o abs, dependiendo de parameter
                conexion.execute(text('''
                    DROP TABLE IF EXISTS evaluation_parameter_value;
                    CREATE TEMP TABLE evaluation_parameter_value (
                        parameter_value FLOAT
                    );
                '''))
                insert_query = text('INSERT INTO evaluation_parameter_value (parameter_value) VALUES (:val)')
                conexion.execute(insert_query, [{'val': v} for v in parameter_value_list_to_process])
    
                if parameter == 'pct':
                    data_below_threshold = 'FLOOR(1.0* c.total_cohorte * p.parameter_value/100.0)::INT'
                    parameter_name = '''concat(cast(round(parameter_value) as text),'_pct')'''
                if parameter == 'abs':
                    data_below_threshold = 'p.parameter_value::INT'
                    parameter_name = '''concat(cast(round(parameter_value) as text),'_abs')'''


                conexion.execute(text(query_evaluation_datos_por_percentil.format(num_below_param_value = data_below_threshold)))

                conexion.execute(text(query_shuffle))

                conexion.execute(text(query_acummulated_shuffles))

                conexion.execute(text(query_union_of_random_shuffles))

                conexion.execute(text(query_for_special_shuffles))

                conexion.execute(text(query_results_for_random_shuffle))

                conexion.execute(text(query_results_for_special_suffles))

                add_evaluations = query_add_evaluations.format(parameter_expression = parameter_name)

                # Agregamos a la tabla custom_evaluation.new:evaluation las nuevas evaluaciones
                conexion.execute(
                    text(add_evaluations),
                    {
                        "exp_hash" : self.experiment_hash,
                        "units" : evaluated_units_str 
                    }
                )

            self.delete_auxliar_table()

    def _evaluationes_faltanes(self, parameter_value_list, parameter, units_str):
        '''
        Retorna una lista de evaluaciones faltantes para el experimento, según el parámetro y las unidades dadas.
        '''
        # Construir patrón para ILIKE en Python
        param_like = f"%{parameter}%"
    
        query_exists_evaluation = text('''
            SELECT DISTINCT parameter
            FROM custom_evaluation.new_evaluation  
            WHERE subset_hash = :units
              AND experiment_hash = :exp_hash
              AND parameter ILIKE :param_like
        ''')
    
        engine = create_engine("postgresql+psycopg2://")
        
        with engine.begin() as conexion:
            df_resultado = pd.read_sql_query(
                query_exists_evaluation,
                conexion,
                params={
                    "units": units_str,
                    "exp_hash": self.experiment_hash,
                    "param_like": param_like
                }
            )
    
        # Calcular faltantes
        evaluaciones_existentes = set(df_resultado['parameter'].values)
        if parameter == 'abs':
            todas_evaluaciones_esperadas = set([f"{p_val}_{parameter}" for p_val in parameter_value_list])
        if parameter == 'pct':
            todas_evaluaciones_esperadas = set([f"{round(100*p_val)}_{parameter}" for p_val in parameter_value_list])
            
        evaluaciones_faltantes = todas_evaluaciones_esperadas - evaluaciones_existentes
    
        return [float(param.split('_')[0]) for param in evaluaciones_faltantes]

    
    def create_auxiliar_table(self, id_units_list, model_group_id_list=None):
        engine = create_engine("postgresql+psycopg2://")

        include_model_group_id = "model_group_id,"
        
        base_where= "WHERE comes_from = ANY(:units_list)"
        params = {"units_list": id_units_list}
    
        if model_group_id_list:
            base_where_for_models = " WHERE m.model_group_id = ANY(:model_group_list)"
            params["model_group_list"] = model_group_id_list
        else:
            base_where_for_models = " WHERE em.experiment_hash = :experiment_hash"
            params["experiment_hash"] = self.experiment_hash
            include_model_group_id = "--" + include_model_group_id
    
        query = text(f'''
        DROP TABLE IF EXISTS custom_evaluation.auxiliar_temporal_prediction2;
        CREATE TABLE custom_evaluation.auxiliar_temporal_prediction2 AS 
        WITH unique_models AS (
            SELECT DISTINCT m.model_id, m.model_group_id
            FROM triage_metadata.models m
            JOIN triage_metadata.experiment_models em
                ON m.model_hash = em.model_hash
            {base_where_for_models}
        ),
        base_data AS (
            SELECT
                rfu.as_of_date,
                rfu.model_id,
                rfu.entity_id,
                rfu.label_value,
                rfu.score,
                rfu.comes_from,
                rfu.goes_to,
                rfu.otra_finalizacion,
                {include_model_group_id}
                COUNT(*) OVER (PARTITION BY rfu.as_of_date, rfu.model_id) AS total_in_group
            FROM custom_evaluation.results_from_unit_and_finalization_info AS rfu
            JOIN unique_models m
                ON m.model_id = rfu.model_id
            {base_where}
        ),
        ranked_data AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY as_of_date, model_id
                    ORDER BY score DESC, entity_id DESC
                ) AS exact_unique_rank
            FROM base_data
        )
        SELECT
            as_of_date,
            model_id,
            entity_id,
            label_value,
            score,
            comes_from,
            goes_to,
            otra_finalizacion,
            {include_model_group_id}
            CUME_DIST() OVER (PARTITION BY as_of_date, model_id ORDER BY score DESC) AS rank_pct_with_ties,
            (exact_unique_rank - 1.0) / NULLIF(total_in_group - 1.0, 0) AS rank_pct_no_ties,
            exact_unique_rank AS rank_abs_no_ties,
            RANK() OVER (PARTITION BY as_of_date, model_id ORDER BY score DESC) AS rank_abs_with_ties
        FROM ranked_data;

        ''')
    
        with engine.begin() as conexion:
            conexion.execute(query, params)




    def delete_auxliar_table(self):
        engine  = create_engine("postgresql+psycopg2://")
        query_delete_aux_table =text( '''
                DROP TABLE IF EXISTS custom_evaluation.auxiliar_temporal_prediction2;
            ''')
        with engine.begin() as conexion:
            conexion.execute(query_delete_aux_table)

    def _drop_predictions_of_experiment(self):
        '''
            Borra todas las predicciones del experimento qhe hay en la tabla 
            custom_evaluation.results_from_unit_and_finalization_info
            Tambien borra los registros de la tabla  custom_evaluation.actual_results_table;
        '''    
        query_delete_predictions_of_experiment =text( '''
                DELETE FROM custom_evaluation.results_from_unit_and_finalization_info rfu
                USING triage_metadata.models m, triage_metadata.experiment_models em
                WHERE rfu.model_id = m.model_id
                  AND m.model_hash = em.model_hash
                  AND em.experiment_hash = '{0}';
            '''.format(self.experiment_hash))

        query_delete_registros =text( '''
                DELETE FROM custom_evaluation.actual_results_table 
                WHERE experiment_hash = '{0}';
            '''.format(self.experiment_hash))

        engine  = create_engine("postgresql+psycopg2://")
        with engine.begin() as conexion:
            conexion.execute(query_delete_predictions_of_experiment)
            conexion.execute(query_delete_registros)

        
            
        
            


