import matplotlib
import numpy as np
import matplotlib.lines as mlines
import plotly.graph_objects as go
import plotly.colors

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

def rgb_tuple_to_str(rgb_tuple):
    return f"rgb({int(rgb_tuple[0]*255)}, {int(rgb_tuple[1]*255)}, {int(rgb_tuple[2]*255)})"


def category_colordict(categories, highlight_grp=None):
    palette = plotly.colors.qualitative.Plotly
    ncyc = int(np.ceil(len(categories) / len(palette)))
    colors = (palette * ncyc)[: len(categories)]
    categories_no_highlight = [cat for cat in categories if cat != highlight_grp]
    colordict = dict(zip(categories_no_highlight, colors))
    if highlight_grp:
        colordict[highlight_grp] = "black"
    return colordict

def category_styledict(colordict, highlight_grp):
    return {
        key: "dash" if key == highlight_grp else "solid"
        for key in colordict.keys()
    }


def plot_bounds(observed_min, observed_max):
    if observed_min >= 0.0 and observed_max <= 1.0:
        plot_min, plot_max = (0.0, 1.0)
    else:
        # 10% padding on the high end
        padding = 0.1 * (observed_max - float(observed_min))
        plot_min = observed_min
        plot_max = observed_max + padding
    
    return plot_min, plot_max


    
def plot_cats(
    frame,
    x_col,
    y_col,
    cat_col="model_type",
    grp_col="model_group_id",
    highlight_grp=None,
    title="",
    x_label="",
    y_label="",
    cmap_name="tab10",
    figsize=[1200, 600],
    dpi=150,
    x_ticks=None,
    y_ticks=None,
    x_lim=None,
    y_lim=None,
    legend_loc=None,
    legend_fontsize=12,
    label_fontsize=12,
    title_fontsize=16,
    label_fcn=None,
    path_to_save=None,
    alpha=0.4,
    colordict=None,
    styledict=None
):

    if label_fcn is None:
        label_fcn = (lambda s: s.split(".")[-1]) if cat_col == "model_type" else (lambda s: s)

    categories = np.unique(frame[cat_col])

    if colordict is None:
        palette = plotly.colors.qualitative.Plotly
        ncyc = int(np.ceil(len(categories) / len(palette)))
        colors = (palette * ncyc)[: len(categories)]
        categories_no_highlight = [cat for cat in categories if cat != highlight_grp]
        colordict = dict(zip(categories_no_highlight, colors))
        if highlight_grp:
            colordict[highlight_grp] = "black"

    if styledict is None:
        styledict = {
            key: "dash" if key == highlight_grp else "solid" for key in colordict.keys()
        }

    fig = go.Figure()
    added_categories = set()

    for grp_val in np.unique(frame[grp_col]):
        df = frame[frame[grp_col] == grp_val]
        cat = df.iloc[0][cat_col]
        show_legend = cat not in added_categories
        if show_legend:
            added_categories.add(cat)

        fig.add_trace(
            go.Scatter(
                x=df[x_col],
                y=df[y_col],
                mode="lines",
                name=label_fcn(cat),
                legendgroup=label_fcn(cat),
                line=dict(
                    color=colordict[cat],
                    dash=styledict[cat],
                    width=2
                ),
                opacity=alpha,
                showlegend=show_legend
            )
        )


    fig.update_layout(
        title=dict(text=title, font=dict(size=title_fontsize), x=0.5),
        xaxis=dict(
            title=dict(text=x_label, font=dict(size=label_fontsize)),
            tickmode="array" if x_ticks is not None else "auto",
            tickvals=x_ticks if x_ticks is not None else None,
            range=x_lim,
        ),
        yaxis=dict(
            title=dict(text=y_label, font=dict(size=label_fontsize)),
            tickmode="array" if y_ticks is not None else "auto",
            tickvals=y_ticks if y_ticks is not None else None,
            range=y_lim,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y= -0.85 if y_col == "regret" else -0.45,
            xanchor="center",
            x=0.5,
            font=dict(size=legend_fontsize)
        ),
        margin=dict(l=20, r=20, t=30, b=30),  # <- aquí
        # width=figsize[0],
        # height=figsize[1]
    )


    # fig.show()
    return fig
    # fig.show(config={"displayModeBar": True, "responsive": True})


    if path_to_save:
        fig.write_image(path_to_save)



def _plot_lines(frame, x_col, y_col, ax, grp_col, colordict, cat_col, styledict, alpha):
    # plot the lines, one for each model group,
    # looking up the color by model type from above
    for grp_val in np.unique(frame[grp_col]):
        df = frame.loc[frame[grp_col] == grp_val]
        cat = df.iloc[0][cat_col]
        df.plot(
            x_col, y_col, ax=ax, c=colordict[cat], style=styledict[cat], legend=False, alpha=alpha
        )


def generate_plot_lines(colordict, label_fcn, styledict):
    plot_lines = []
    # plot_labs = []
    for cat_val in sorted(colordict.keys()):
        # http://matplotlib.org/users/legend_guide.html
        lin = mlines.Line2D(
            xdata=[],
            ydata=[],
            linestyle=styledict[cat_val],
            color=colordict[cat_val],
            label=label_fcn(cat_val),
        )
        plot_lines.append(lin)
        # plot_labs.append(mt)
    return plot_lines


def _config_axes(
    ax,
    x_ticks,
    y_ticks,
    x_lim,
    y_lim,
    
    title,
    title_fontsize,
    x_label,
    y_label,
    label_fontsize,
):
    if x_ticks is not None:
        ax.set_xticks(x_ticks)
    elif x_lim is not None:
        ax.set_xlim(x_lim)
    else:
        ax.set_xlim([0, 1.1])

    if y_ticks is not None:
        ax.set_yticks(y_ticks)
    elif y_lim is not None:
        ax.set_ylim(y_lim)
    else:
        ax.set_ylim([0, 1.1])
    ax.set_title(title, fontsize=title_fontsize)
    ax.set_ylabel(y_label, fontsize=label_fontsize)
    ax.set_xlabel(x_label, fontsize=label_fontsize)


def _get_leaf(path):
    return path.rsplit(".", 1)[-1]


def _no_op(arg):
    return arg

