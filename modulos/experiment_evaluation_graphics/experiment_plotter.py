import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

def plot_stacked_area(df, title="Evolución de Cohorte y Positivos",  show_plot = False, return_plot = True):
    # Asegúrate de que la columna de fechas sea tipo datetime
    df['evaluation_start_time'] = pd.to_datetime(df['evaluation_start_time'])

    # Calcula los no positivos para que se apilen sobre los positivos
    df['total_non_positive'] = df['num_labeled_examples'] - df['num_positive_labels']

    fig = go.Figure()

    # Área de positivos
    fig.add_trace(go.Scatter(
        x=df['evaluation_start_time'],
        y=df['num_positive_labels'],
        name='Etiquetas Positivas',
        mode='lines',
        stackgroup='one',
        line=dict(width=0.5, color='rgba(222,45,38,0.8)'),
        fillcolor='rgba(222,45,38,0.4)',
        hoverinfo='x+y'
    ))

    # Área de no positivos
    fig.add_trace(go.Scatter(
        x=df['evaluation_start_time'],
        y=df['total_non_positive'],
        name='Etiquetas negativas',
        mode='lines',
        stackgroup='one',
        line=dict(width=0.5, color='rgba(55,128,191,0.8)'),
        fillcolor='rgba(55,128,191,0.4)',
        hoverinfo='x+y'
    ))

    fig.update_layout(
        title=title,
        xaxis=dict(title='Fecha de Evaluación', tickformat='%b %Y'),
        yaxis=dict(title='Número de Carpetas'),
        hovermode='closest',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        template='plotly_white',
        margin=dict(t=75, b=30, l=30, r=20),
        height=400
    )

    if show_plot:
        fig.show()
    if return_plot:
        return fig



def plot_best_models_heatmap(df: pd.DataFrame, title: str = '', show_plot = False, return_plot = True) -> go.Figure:
    # Paso 1: construir diccionario de modelo → posiciones en las que aparece
    model_positions = {}

    for row_idx, row in df.iterrows():
        for col in df.columns:
            model_id = row[col]
            model_positions.setdefault(model_id, []).append(row_idx)

    # Paso 2: contar apariciones y calcular promedio de posición
    model_stats = {
        model_id: {
            'count': len(pos_list),
            'mean_position': np.mean(pos_list)
        }
        for model_id, pos_list in model_positions.items()
    }

    # Paso 3: elegir modelo más frecuente con desempate por promedio de posición
    max_count = max(stat['count'] for stat in model_stats.values())
    top_candidates = {m: stat for m, stat in model_stats.items() if stat['count'] == max_count}
    best_model = min(top_candidates.items(), key=lambda item: item[1]['mean_position'])[0]

    # Paso 4: construir máscara booleana para resaltar solo donde aparece ese modelo
    highlight_mask = df == best_model
    z_vals = np.where(highlight_mask, 1, 0)
    text_values = df.astype(str)

    # Colores
    base_color = "#c7e9b4"
    highlight_color = "#238b45"  # Verde medio oscuro (más legible sobre texto negro)


    fig = go.Figure(data=go.Heatmap(
        z=z_vals,
        x=df.columns,
        y=[f"Pos {i}" for i in df.index],
        text=text_values.values,
        texttemplate="%{text}",
        textfont={"color": "black"},
        colorscale=[[0, base_color], [1, highlight_color]],
        showscale=False,
        hoverinfo="skip"
    ))

    fig.update_layout(
        title={
            "text": title,
            "x": 0.5,
            "xanchor": "center",
            "font": {"size": 20}
        },
        xaxis_title="Criterios de selección",
        yaxis_title="Posición en el ranking (0 es mejor)",
        yaxis_autorange='reversed',  # 0 arriba, como en tu input
        template="plotly_white",
        height=500,
        margin=dict(t=75, b=30, l=30, r=20),
    )

    print(f"✅ Modelo seleccionado como mejor: {best_model}")
    print(f"🔢 Apariciones en el top: {model_stats[best_model]['count']}, "
          f"Promedio de posición: {model_stats[best_model]['mean_position']:.2f}")

    if show_plot:
        fig.show()
    if return_plot:
        return fig




def _graficar_performance_by_model_group(
    df,
    custom_title="Precisión por modelo y tipo",
    metric='performance',
    parameter=None
):

    df["hyperparameters_str"] = df["hyperparameters"].apply(
    lambda d: ', '.join(f"{k}={v}" for k, v in d.items()) if isinstance(d, dict) else str(d))

    color_map = px.colors.qualitative.Plotly
    tipo_color = {
        tipo: color_map[i % len(color_map)]
        for i, tipo in enumerate(df["tipo"].unique())
    }

    fig = go.Figure()

    mostrar_aciertos = metric == 'precision' and 'abs' in (parameter or '')
    maximo = None

    if mostrar_aciertos:
        try:
            maximo = int(parameter.split('_')[0])
        except Exception as e:
            print(f"No se pudo procesar el eje secundario: {e}")
            mostrar_aciertos = False

    for i, (model_group, df_group) in enumerate(df.groupby("model_group")):
        tipo = df_group["tipo"].iloc[0]
        aciertos = df_group["preckstoch"] * maximo if mostrar_aciertos else None

        customdata_cols = [
            df_group["m_id"],
            [model_group] * len(df_group),
            df_group["hyperparameters_str"]
        ]
        if mostrar_aciertos:
            customdata_cols.append(aciertos)

        customdata = list(zip(*customdata_cols))

        hovertemplate = (
            "Fecha eval: %{x|%Y-%m-%d}<br>"
            "Precisión: %{y:.2f}<br>"
            "Modelo: %{customdata[0]}<br>"
            "Grupo: %{customdata[1]}<br>"
            "Hyperparams: %{customdata[2]}<br>"
        )
        if mostrar_aciertos:
            hovertemplate += "Aciertos: %{customdata[3]:.0f}<br>"

        hovertemplate += "Tipo: " + tipo + "<extra></extra>"

        fig.add_trace(go.Scatter(
            x=df_group["eval_end_t"],
            y=df_group["preckstoch"],
            mode="lines+markers",  # para hitbox amplia
            marker=dict(opacity=0, size=8),  # marcadores invisibles
            name=tipo,
            legendgroup=tipo,
            showlegend=not any(t["legendgroup"] == tipo for t in fig.data),
            line=dict(color=tipo_color[tipo]),
            yaxis="y1",
            customdata=customdata,
            hovertemplate=hovertemplate
        ))

    layout_config = dict(
        yaxis=dict(
            title=metric.capitalize(),
            range=[0, 1]
        ),
        xaxis=dict(
            title="Fechas de evaluación"
        ),
        legend_title="Tipo de modelo",
        title=dict(text=custom_title, x=0.5),
        # title=custom_title,
        template="plotly_white",
        hovermode="closest",  # hover individual, no agrupado
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-.45,
            xanchor="center",
            x=0.5
        ),
        margin=dict(t=75, b=30, l=30, r=20),
    )

    if mostrar_aciertos:
        layout_config["yaxis2"] = dict(
            title='Aciertos',
            overlaying='y',
            side='right',
            range=[0, maximo],
            showgrid=False
        )

        fig.add_trace(go.Scatter(
            x=df["eval_end_t"],
            y=df["preckstoch"] * maximo,
            mode="lines",
            line=dict(color="rgba(0,0,0,0)"),
            name="Aciertos (escala secundaria)",
            yaxis="y2",
            showlegend=False
        ))

    fig.update_layout(**layout_config)

    return fig




        