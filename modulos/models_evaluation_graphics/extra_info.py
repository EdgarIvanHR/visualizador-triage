# módulo para generar y graficar infromación extra  
import plotly.graph_objects as go
import plotly.express as px
from modulos.table_generator.carga_de_datos import DataLoader as dl
from sqlalchemy import create_engine,  text, bindparam
import pandas as pd


def graficar_shared_entities_plotly(df_shared, model_group_id, title = '', show_plot=False,
    return_plot=True):
    """
    Grafica con Plotly el número de entidades compartidas entre un model_group_id
    y los demás grupos, a lo largo del tiempo.

    Parámetros:
    - df_shared: DataFrame con columnas ['as_of_date', 'other_group_id', 'shared_count']
    - model_group_id: el grupo base que se está comparando
    """
    fig = px.line(
        df_shared,
        x='as_of_date',
        y='shared_count',
        color='other_group_id',
        markers=True,
        title=title,
        labels={
            'as_of_date': 'Fecha',
            'shared_count': 'Entidades compartidas',
            'other_group_id': 'Comparado con'
        }
    )
    fig.update_layout(
        legend_title_text='Grupo comparado',
        xaxis_title='Fecha',
        yaxis_title='Entidades compartidas',
        title_x=0.5
    )

    if show_plot:
        fig.show()

    if return_plot:
        return fig


def plot_stacked_area_plotly(
    df_input,
    date_col,
    category_col,
    count_col='count',
    title='Distribución de categorías en el tiempo',
    top_n_hover=10,
    show_plot=False,
    return_plot=True
):
    """
    Gráfico de áreas apiladas en Plotly con paleta personalizada de al menos 50 colores.
    """
    # --- Paleta extendida de colores ---
    extended_palette = [
        "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2",
        "#7f7f7f", "#bcbd22", "#17becf", "#393b79", "#637939", "#8c6d31", "#843c39",
        "#7b4173", "#3182bd", "#31a354", "#756bb1", "#636363", "#e6550d", "#969696",
        "#9ecae1", "#a1d99b", "#bcbddc", "#d9d9d9", "#fdae6b", "#bdbdbd", "#c6dbef",
        "#c7e9c0", "#dadaeb", "#f0f0f0", "#fd8d3c", "#5254a3", "#6baed6", "#9e9ac8",
        "#6baed6", "#74c476", "#a6bddb", "#a1d99b", "#bcbddc", "#d9d9d9", "#e34a33",
        "#756bb1", "#31a354", "#c49c94", "#fdd0a2", "#addd8e", "#9ecae1", "#fdae6b",
        "#c994c7", "#bdbdbd", "#e7ba52", "#bd9e39", "#17becf", "#e6550d", "#8c564b",
        "#7f7f7f", "#d62728", "#bcbd22", "#1f77b4"
    ]

    df = df_input.copy()
    df[category_col] = df[category_col].apply(lambda x: x[:50] if isinstance(x, str) else x)
    # Pivot y ordenar fechas
    pivot_df = df.pivot(index=date_col, columns=category_col, values=count_col).fillna(0)
    pivot_df = pivot_df.sort_index()

    # Ordenar por total
    total_por_categoria = pivot_df.sum().sort_values(ascending=False)
    pivot_df = pivot_df[total_por_categoria.index]

    # Top categorías para hover
    top_categorias = set(total_por_categoria.head(top_n_hover).index)

    # Asignar colores según orden
    categorias = list(pivot_df.columns)
    color_map = {
        cat: extended_palette[i % len(extended_palette)]
        for i, cat in enumerate(categorias)
    }

    # Crear figura
    fig = go.Figure()
    for cat in categorias:
        hover = 'x+y+name' if cat in top_categorias else 'skip'
        fig.add_trace(go.Scatter(
            name=str(cat),
            x=pivot_df.index,
            y=pivot_df[cat],
            mode='lines',
            stackgroup='one',
            groupnorm='',
            hoverinfo=hover,
            line=dict(color=color_map[cat])
        ))

    fig.update_layout(
        title=title,
        xaxis_title='Fecha',
        yaxis_title='Número de entidades',
        hovermode='x unified',
        template='plotly_white',
        legend=dict(title='Categoría', orientation='v', x=1.02, y=1),
        margin=dict(l=60, r=180, t=60, b=60),
        height=500,
    )

    if show_plot:
        fig.show()

    if return_plot:
        return fig





class ModelGroupsExtraInfo():
    def __init__(self,id_units_list, model_group_id_list, top_k):

        self.id_units_list = id_units_list        
        self.model_group_id_list = model_group_id_list
        self.top_k= top_k

        
        # Creamos la tabla auxiliar con las predicciones de los modelos sobre las unidade
        data_loader = dl(experiment_hash = 'irrelevante')
        data_loader.create_auxiliar_table(id_units_list = self.id_units_list, model_group_id_list = self.model_group_id_list )

        # obtener el df con la información de lo model groups en las unidades 
        query_top_k = f'''
        create temp table topk_table as
        select
        as_of_date,
        model_id,
        entity_id,
        label_value,
        comes_from,
        goes_to,
        otra_finalizacion,
        rank_abs_with_ties,
        model_group_id
        from custom_evaluation.auxiliar_temporal_prediction2
        where rank_abs_no_ties <= {self.top_k}
        '''
        
        query_distribucion_tiempo_finlaizaciones = '''
                create temp table tiempo_fin as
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
                from topk_table as ac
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
        
        query_distribucion_tiempo_existiendo = '''
                create temp table tiempo_existiendo as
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
                	) as meses_existiendo,
                    min(
                	    case 
                	        when e.tipo_evento = 'iniciada' 
                	        then extract(day from ac.as_of_date - e.date )::float / 30.44
                	        else null
                	    end
                	) as meses_en_unidad
                from topk_table as ac
                left join ontology.eventos as e
                on ac.entity_id = e.entity_id
                and e.date <= ac.as_of_date 
                group by ac.entity_id, ac.as_of_date
                )
                select 
                	DISTINCT entity_id, as_of_date, meses_existiendo, meses_en_unidad
                from full_distribucion_existencia;
                '''
        
        query_topk_extra_info = '''
        create temp table topk_extra_info as
        with unique_entities as (
        select
            entity_id,
            min(principal_crime) as principal_crime
        from ontology.entities
        group by entity_id
        )
        select
            topk.*,
            coalesce(tf.meses_en_finalizar, -1) as meses_en_finalizar,
            coalesce(te.meses_existiendo, -1) as meses_existiendo,                --  no pasa, pero igual lo pongo
            coalesce(te.meses_en_unidad, -1) as meses_en_unidad,                   --  no pasa, pero igual lo pongo
            e.principal_crime
        from topk_table as topk
        left join tiempo_fin as tf
        on topk.entity_id = tf.entity_id and topk.as_of_date = tf.as_of_date
        left join tiempo_existiendo as te
        on topk.entity_id = te.entity_id and topk.as_of_date = te.as_of_date
        left join unique_entities as e
        on e.entity_id =topk.entity_id;
        '''
        
        query_traducir_ids = """
        with distinct_units as (
        select distinct id_unit, "UNIDAD" as unidad from clean.units)
        select 
            tk.*,
            rs.name as criterio_de_finaizacion,
            u.unidad as siguiente_unidad,
            c.crime as tipo_crimen
        from topk_extra_info as tk 
        left join clean.research_status as rs
        on rs.research_status_id = tk.otra_finalizacion
        left join distinct_units u
        on u.id_unit = tk.goes_to
        left join clean.crime as c
        on c.id_crime = tk.principal_crime
        """
        
        engine = create_engine("postgresql+psycopg2://")
        
        with engine.begin() as conexion:
            conexion.execute(query_top_k)
            conexion.execute(query_distribucion_tiempo_finlaizaciones)
            conexion.execute(query_distribucion_tiempo_existiendo)
            conexion.execute(query_topk_extra_info)
            df_extra_info_top_k = pd.read_sql(query_traducir_ids,conexion)
        
        df_extra_info_top_k['criterio_de_finaizacion'] = df_extra_info_top_k.apply(
            lambda x: "no_finaliza" if x['label_value'] == 0
            else ("cambio_unidad" if x['label_value'] == 1 and x['otra_finalizacion'] == -1
                  else x['criterio_de_finaizacion']),
            axis=1
        )
        
        df_extra_info_top_k['siguiente_unidad'] = df_extra_info_top_k.apply(
            lambda x: x['siguiente_unidad'] if x['label_value'] == 1 and x['otra_finalizacion'] == -1
                  else None,
            axis=1
        )

        self.df_extra_info_top_k = df_extra_info_top_k


    def preparar_dfs_overlap(self):
        """
        Para cada model_group_id g_i en model_group_ids construye un DataFrame con:
          - as_of_date
          - other_group_id (g_j != g_i)
          - shared_count: cantidad de entity_id que aparecen en ambos grupos en esa fecha.
        Devuelve un dict {g_i: df_shared_i}.
        """
        # Asegurarnos de tipo fecha
        df = self.df_extra_info_top_k
        df['as_of_date'] = pd.to_datetime(df['as_of_date'])
        
        # Map de modelos por grupo
        modelos_por_grupo = {
            g: set(df[df['model_group_id'] == g]['model_id'].unique())
            for g in self.model_group_id_list
        }
        # Sub-DataFrames por grupo
        df_por_grupo = {
            g: df[df['model_id'].isin(modelos_por_grupo[g])].copy()
            for g in self.model_group_id_list
        }
        
        result_dfs = {}
        for g_i in self.model_group_id_list:
            df_i = df_por_grupo[g_i]
            otros = [g for g in self.model_group_id_list if g != g_i]
            registros = []
            
            for g_j in otros:
                df_j = df_por_grupo[g_j]
                # fechas en común
                fechas = sorted(set(df_i['as_of_date']).intersection(df_j['as_of_date']))
                for fecha in fechas:
                    ent_i = set(df_i[df_i['as_of_date'] == fecha]['entity_id'])
                    ent_j = set(df_j[df_j['as_of_date'] == fecha]['entity_id'])
                    shared = ent_i & ent_j
                    registros.append({
                        'as_of_date': fecha,
                        'other_group_id': g_j,
                        'shared_count': len(shared)
                    })
            
            df_shared = pd.DataFrame(registros)
            result_dfs[g_i] = df_shared
        
        return result_dfs

    def graficar_overlap(self):

        dfs_overlap = self.preparar_dfs_overlap()

        gaficas_overlap ={}
        for model_group in set(self.model_group_id_list):
            title = "Carpetas compartidas entre el grupo {0}  y los grupos de modelos {1}".format(model_group, set(self.model_group_id_list) - set([model_group]))
            fig_mg = graficar_shared_entities_plotly(dfs_overlap[model_group], model_group, title = title)
            gaficas_overlap[model_group] = fig_mg
            
        return gaficas_overlap


    def preparar_dfs_distribucion_cat(self, categoria='principal_crime'):
        """
        Devuelve:
        - un df base de distribución de categorías para g1
        - una lista de dfs comparativos para entidades que están en g1 pero no en los otros grupos
        """
        
        # Asegurar tipo fecha
        df = self.df_extra_info_top_k.copy()
        df['as_of_date'] = pd.to_datetime(df['as_of_date'])
    
        # Filtrar modelos por grupo
        modelos_por_grupo = {
            g: set(df[df['model_group_id'] == g]['model_id'].unique())
            for g in self.model_group_id_list
        }
    
        # Filtrar entidades por grupo y fecha
        df_por_grupo = {
            g: df[df['model_id'].isin(modelos_por_grupo[g])].copy()
            for g in self.model_group_id_list
        }
    
        df_reesults = { g : df_por_grupo[g].groupby(['as_of_date', categoria]).size().reset_index(name='count')
                        for g in self.model_group_id_list
        }
    
        return df_reesults

    def graficar_distribution(self, categoria='principal_crime'):
        dfs_distribucion_categorias  = self.preparar_dfs_distribucion_cat(categoria = categoria)
        
        gaficas_disrtibucion ={}
        for model_group in set(self.model_group_id_list):
            title = "Distribución de {0} en el top {1} de carpetas seleccionadas por el grupo {2}".format(categoria,self.top_k, model_group)
            fig_mg = plot_stacked_area_plotly(dfs_distribucion_categorias[model_group],'as_of_date', category_col = categoria, title = title)
            gaficas_disrtibucion[model_group] = fig_mg
            
        return gaficas_disrtibucion


    def graficar_cantidad_menores_unificado(
        self,
        tiempo_col='meses_en_finalizar',
        show_plot=False,
        return_plot=True
    ):
    
        df = self.df_extra_info_top_k.copy()
        df['as_of_date'] = pd.to_datetime(df['as_of_date'])
    
        tiempo_labels = {
            'meses_en_finalizar': 'Meses en finalizar',
            'meses_existiendo': 'Meses existiendo',
            'meses_en_unidad': 'Meses en unidad'
        }
        y_label = tiempo_labels.get(tiempo_col, tiempo_col)
    
        umbrales = [3, 4, 6]
        tonalidades = [0.3, 0.6, 1.0]
    
        title = f"Cantidad por model_group_id y umbral"
    
        # Orden descendente de grupos y umbrales para insertar trazas en el orden deseado
        grupos = sorted(df['model_group_id'].unique(), reverse=False)
        umbrales_desc = sorted(umbrales, reverse=True)
        tonalidades_desc = [tonalidades[umbrales.index(u)] for u in umbrales_desc]
    
        # paleta_base = px.colors.qualitative.Plotly
        paleta_base = [
        '#FF0000',  # rojo
        '#00FF00',  # verde
        '#0000FF',  # azul
        '#FFA500',  # naranja
        '#800080',  # morado
        '#FFFF00',  # amarillo
        '#000000',  # negro
        '#FFFFFF'   # blanco
    ]
    
    
        # Símbolos para cada grupo (ajusta si hay muchos grupos)
        simbolos = ['🔴','🟢', '🔵',  '🟠', '🟣', '🟡', '⚫', '⚪']
        simbolo_grupo = {g: simbolos[i % len(simbolos)] for i, g in enumerate(grupos)}
    
        # Colores para cada grupo
        colores_grupo = {g: paleta_base[i % len(paleta_base)] for i, g in enumerate(grupos)}
    
        fig = go.Figure()
    
        # Construir un diccionario con la info de hover para cada umbral y fecha
        # Esto evitará repetir código dentro de los bucles
    
        # Pre-filtramos por tiempo_col para acelerar
        df_filtrada = df[df[tiempo_col] > -0.5]
    
        # Diccionario: {umbral: {fecha: texto_hover}}
        hover_texts_por_umbral = {}
    
        for u in umbrales_desc:
            df_u = df_filtrada[df_filtrada[tiempo_col] < u]
            if df_u.empty:
                hover_texts_por_umbral[u] = {}
                continue
    
            detalle = (
                df_u
                .groupby(['as_of_date', 'model_group_id', 'model_id'])
                .size()
                .reset_index(name='cantidad')
            )
    
            hover_texts_por_fecha = {}
            for fecha in detalle['as_of_date'].unique():
                fecha_fmt = pd.Timestamp(fecha).strftime('%Y-%m-%d')
                fila_fecha = detalle[detalle['as_of_date'] == fecha].sort_values('cantidad', ascending=False)
    
                texto = f"<b>{fecha_fmt}</b><br><b>Umbral: <{u} meses</b><br><br>"
                for _, r in fila_fecha.iterrows():
                    texto += f"{simbolo_grupo[r['model_group_id']]} Grupo {r['model_group_id']} | Modelo: {r['model_id']} | Cantidad: {r['cantidad']}<br>"
    
                hover_texts_por_fecha[fecha_fmt] = texto
            hover_texts_por_umbral[u] = hover_texts_por_fecha
    
        # Ahora insertamos las trazas en orden deseado (grupo descendente, umbral descendente)
        for g in grupos:
            for u, alpha in zip(umbrales_desc, tonalidades_desc):
                df_u = df[(df[tiempo_col] > -0.5) & (df[tiempo_col] < u) & (df['model_group_id'] == g)]
                if df_u.empty:
                    continue
    
                detalle = (
                    df_u
                    .groupby(['as_of_date', 'model_id'])
                    .size()
                    .reset_index(name='cantidad')
                )
    
                resumen = (
                    detalle
                    .groupby('as_of_date')['cantidad']
                    .sum()
                    .reset_index()
                    .rename(columns={'cantidad': 'total'})
                )
    
                hover_texts = []
                for f in resumen['as_of_date']:
                    f_str = pd.Timestamp(f).strftime('%Y-%m-%d')
                    # El texto hover contiene info de *todos* los grupos para ese umbral y fecha
                    # Aquí queremos solo la info para el umbral y la fecha actual
                    texto = hover_texts_por_umbral[u].get(f_str, "")
                    hover_texts.append(texto)
    
                fig.add_trace(go.Scatter(
                    x=resumen['as_of_date'],
                    y=resumen['total'],
                    mode='lines+markers',
                    name=f'Grupo {g} - <{u} meses',
                    line=dict(color=colores_grupo[g], width=2),
                    opacity=alpha,
                    hoverinfo='text',
                    hovertext=hover_texts,
                    showlegend=True
                ))
    
        fig.update_layout(
            title=title,
            xaxis_title='Fecha de predicción',
            yaxis_title='Cantidad de entidades',
            template='plotly_white',
            hovermode='closest',
            legend=dict(
                orientation='v',
                x=1.01,
                y=1,
                traceorder='normal'  # Usa orden de inserción para la leyenda
            ),
            margin=dict(l=60, r=180, t=60, b=60),
            height=600,
            width=1000
        )
    
        if show_plot:
            fig.show()
    
        if return_plot:
            return fig

