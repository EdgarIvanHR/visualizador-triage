import plotly.graph_objects as go
import pandas as pd
import numpy as np
import plotly.express as px
from itertools import cycle
from plotly.colors import qualitative
from scipy.stats import gaussian_kde
import re


def graficar_tiempos_fin_topk_hist_plotly(
    data,
    y_variable='meses_en_finalizar',
    title=None,
    show_plot=False,
    return_plot=True
):
    df = data.copy()
    df['as_of_date'] = pd.to_datetime(df['as_of_date'])
    df['mes'] = df['as_of_date'].dt.to_period('M').dt.to_timestamp()
    df['mes_str'] = df['mes'].dt.strftime('%Y-%m-%d')

    # Etiquetas dinámicas
    y_labels = {
        'meses_en_finalizar': 'Meses en finalizar',
        'meses_existiendo': 'Meses existiendo'
    }
    y_label = y_labels.get(y_variable, y_variable)

    if title is None:
        title = f'Distribución de {y_label.lower()} (por fecha de corte)'

    max_y = int(df[y_variable].max()) + 2
    fechas_ordenadas = sorted(df['mes_str'].unique())

    fig = go.Figure()

    for mes in fechas_ordenadas:
        subset = df[df['mes_str'] == mes]
        fig.add_trace(go.Box(
            y=subset[y_variable],
            name=mes,
            boxmean=True,
            boxpoints='outliers',
            marker_color='steelblue',
            line_color='darkblue',
            showlegend=False
        ))

        total = len(subset)
        fig.add_trace(go.Scatter(
            x=[mes],
            y=[subset[y_variable].max() + 1],
            text=[f'Total: {total}'],
            mode='text',
            showlegend=False
        ))

    fig.update_layout(
        title=title,
        xaxis_title='Fecha de predicción',
        yaxis_title=y_label,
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



# def graficar_persistencia_topk(df, top_k, title='', show_plot=False, return_plot=True):

def graficar_persistencia_topk(df,  top_k, title='', show_plot=False, return_plot=True , margen_x=2, margen_y=1):
    """
    df: DataFrame con columnas ['as_of_date', 'predictions_persisting', 'entity_id']
    margen_x: margen extra en días para eje x
    margen_y: margen extra para eje y (persistencia)
    """

    # Agrupar conteos
    resumen = df.groupby(['as_of_date', 'predictions_persisting']).size().reset_index(name='count')
    resumen = resumen.sort_values('as_of_date')
    fechas = resumen['as_of_date'].drop_duplicates().sort_values().tolist()

    frames = []
    for i in range(1, len(fechas) + 1):
        df_parcial = resumen[resumen['as_of_date'] <= fechas[i-1]]

        x_vals = df_parcial['as_of_date']
        y_vals = df_parcial['predictions_persisting']

        # Calcular rangos dinámicos con margen
        x_min = x_vals.min() - pd.Timedelta(days=margen_x)
        x_max = x_vals.max() + pd.Timedelta(days=margen_x)

        y_min = y_vals.min() - margen_y
        y_max = y_vals.max() + margen_y

        scatter = go.Scatter(
            x=x_vals,
            y=y_vals,
            mode='markers',
            marker=dict(
                size=df_parcial['count'],
                sizemode='area',
                sizeref=5.*max(df_parcial['count'])/(40.**2),  # ajusta tamaño burbujas
                sizemin=4,
                color=df_parcial['count'],
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title='Número de carpetas')
            ),
            text=[f'Fecha: {x.date()}<br>Persistencia: {y}<br>Count: {c}' 
                  for x, y, c in zip(x_vals, y_vals, df_parcial['count'])]
        )

        frames.append(go.Frame(
            data=[scatter],
            name=str(fechas[i-1].date()),
            layout=go.Layout(
                xaxis=dict(range=[x_min, x_max]),
                yaxis=dict(range=[y_min, y_max])  
            )
        ))

    # Layout inicial sin rango fijo en y
    fig = go.Figure(
        data=[go.Scatter(x=[], y=[], mode='markers')],
        frames=frames,
        layout=go.Layout(
            title=f'Animación dinámica de persistencia de carpetas del top {top_k}',
            xaxis=dict(title='Fecha de evaluación', autorange=True),
            yaxis=dict(title='Nivel de Persistencia', autorange=True),
            updatemenus=[dict(
                type='buttons',
                showactive=False,
                y=1,
                x=1.15,
                xanchor='right',
                yanchor='top',
                buttons=[
                    dict(label='Play',
                         method='animate',
                         args=[None, {"frame": {"duration": 700, "redraw": True}, "fromcurrent": True}]),
                    dict(label='Pause',
                         method='animate',
                         args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}])
                ]
            )]
        )
    )

    if show_plot:
        fig.show()

    if return_plot:
        return fig


def plot_aggregated_feature_importance_over_time(df,title='', show_plot=False, return_plot=True):
    
    # Asegúrate de que la fecha esté en datetime
    df['evaluation_start_time'] = pd.to_datetime(df['evaluation_start_time'])
    
    # Ordenar por grupo y fecha
    df_sorted = df.sort_values(['feature_group', 'evaluation_start_time'])
    
    # Calcular área bajo la curva por grupo
    area_por_grupo = (
        df_sorted
        .groupby('feature_group')
        .apply(lambda g: np.trapz(
            g['importance_aggregate'],
            x=g['evaluation_start_time'].astype(np.int64))
        )
        .sort_values(ascending=False)
    )
    
    # Orden final de grupos
    group_order = area_por_grupo.index.tolist()
    
    # Paleta de colores larga
    palette = qualitative.Dark24 + qualitative.Plotly + qualitative.Set3
    color_cycle = cycle(palette)
    group_color_map = {group: next(color_cycle) for group in group_order}
    
    # Crear figura vacía
    fig = go.Figure()
    
    # Agregar trazas en orden controlado
    for group in group_order:
        df_group = df_sorted[df_sorted['feature_group'] == group]
        fig.add_trace(
            go.Scatter(
                x=df_group['evaluation_start_time'],
                y=df_group['importance_aggregate'],
                mode='lines',
                name=group,
                line=dict(color=group_color_map[group]),
                hovertemplate=(
                    f"<b>Feature Group:</b> {group}<br>"
                    "Fecha: %{x|%Y-%m-%d}<br>"
                    "Importancia: %{y:.4f}<br>"
                    "Model ID: %{customdata[0]}"
                ),
                customdata=df_group[['model_id']].values
            )
        )
    
    # Layout
    fig.update_layout(
        title=title,
        xaxis_title="Fecha de evaluación",
        yaxis_title="Importancia agregada",
        legend_title="Grupo de features",
        hovermode="closest"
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
            sub_df = df[df['feature'] == feature].sort_values('evaluation_start_time')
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
















## ---------------------------->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>-------------<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<-------------------------#
## ---------------------------->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>-------------<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<-------------------------#
## ---------------------------->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>   SINGLE MODEL <<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<-------------------------#
## ---------------------------->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>      GRAPHIC     <<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<-------------------------#
## ---------------------------->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>   FUNCTIONS    <<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<-------------------------#
## ---------------------------->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>-------------<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<-------------------------#
## ---------------------------->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>-------------<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<-------------------------#





def plot_precision_recall(df, title="Precisión vs Recall por tamaño del corte", show_plot=False, return_plot=True):
    df = df.copy()

    # calcular % del total de entidades
    df["pct_selected"] = df["num_labeled_above_threshold"] / df["num_labeled_examples"]

    # etiqueta: "num_above_threshold (x %)"
    df["x_label"] = (
        df["num_labeled_above_threshold"].astype(int).astype(str)
        + " (" + (df["pct_selected"] * 100).round(1).astype(str) + "%)"
    )

    # ordenar por num_labeled_above_threshold
    df = df.sort_values("num_labeled_above_threshold")

    df_precision = df[df["metric"] == "precision@"]
    df_recall = df[df["metric"] == "recall@"]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_precision["x_label"],
        y=df_precision["stochastic_value"],
        mode='lines+markers',
        name='Precision',
        line=dict(color='steelblue')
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
        xaxis_title="Tamaño del corte (número de entidades y % del total)",
        yaxis_title="Valor estocástico",
        yaxis=dict(range=[0, 1]),
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
        template="plotly_white"
    )

    fig.update_layout(
        legend=dict(
            x=1.02,          # un poquito fuera del área de la gráfica
            y=0.5,           # centrado vertical
            xanchor="left",  # se ancla el lado izquierdo de la leyenda
            yanchor="middle" # se ancla el centro vertical de la leyenda
        )
    )


    if show_plot:
        fig.show()

    if return_plot:
        return fig



def plot_scores_plotly(df_scores, title, show_plot=False, return_plot=True):
    if not {'score', 'label_value'}.issubset(df_scores.columns):
        raise ValueError("El DataFrame debe contener las columnas 'score' y 'label_value'.")

    df_scores['label_value'] = df_scores['label_value'].astype(str)
    colors = [
        'rgba(99,110,250,0.4)',  # Azul
        'rgba(239,85,59,0.4)',   # Rojo
        'rgba(0,204,150,0.4)',   # Verde
        'rgba(171,99,250,0.4)',  # Morado
        'rgba(255,161,90,0.4)'   # Naranja
    ]

    kde_fills = []
    score_min = df_scores['score'].min()
    score_max = df_scores['score'].max()
    x_vals = np.linspace(score_min, score_max, 300)  # Resolución de curva

    for i, label in enumerate(sorted(df_scores['label_value'].unique())):
        filtered = df_scores[df_scores['label_value'] == label]
        if len(filtered) < 2:
            continue

        kde = gaussian_kde(filtered['score'])
        y_vals = kde(x_vals)
        color = colors[i % len(colors)]

        kde_fills.append(
            go.Scatter(
                x=x_vals,
                y=y_vals,
                mode='lines',
                name=f"KDE Label {label}",
                line=dict(color=color.replace('0.4', '1.0'), width=2),
                fill='tozeroy',
                fillcolor=color,
                hoverinfo='x+y+name'
            )
        )

    layout = go.Layout(
        title=dict(text=title, x=0.5, font=dict(size=22)),
        xaxis=dict(
            title=dict(text="Score", font=dict(size=18)),
            showgrid=True,
            gridcolor='lightgray',
            range=[score_min, score_max]
        ),
        yaxis=dict(
            title=dict(text="Densidad", font=dict(size=18)),
            showgrid=True,
            gridcolor='lightgray'
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.3,
            xanchor="center",
            x=0.5,
            font=dict(size=14)
        ),
        template="plotly_white",
        margin=dict(t=80, b=100)
    )

    fig = go.Figure(data=kde_fills, layout=layout)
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

