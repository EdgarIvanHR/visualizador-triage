import verboselogs, logging
logger = verboselogs.VerboseLogger(__name__)

import os
import numpy as np
import pandas as pd


from triage.component.audition.distance_from_best import DistanceFromBestTable , BestDistancePlotter # <- herenci de clases
from modulos.triage_modificado.audition.plotting import plot_cats, plot_bounds, category_colordict, category_styledict # <- el mío 
from triage.component.audition.metric_directionality import sql_rank_order, value_agg_funcs
from triage.component.audition.utils import str_in_sql



# -------------------------------------------------------------------------------------------------------------------------------------------------------
# -------------------------------------------------------------------------------------------------------------------------------------------------------
# -------------------------------------------------------------------------------------------------------------------------------------------------------
# Vamos a hacer una modificación al método _populate()  del módulo triage.component.audition.distance_from_best.DistanceFromBest
# que genera la tabla de distancias (en psql) requerida por audition


class MyDistanceFromBestTable(DistanceFromBestTable):
    
    def __init__(self, db_engine, models_table, distance_table, agg_type, subset = '',evaluation_table = 'test_results.evaluations'):
        super().__init__(db_engine, models_table, distance_table, agg_type)
        self.subset = subset
        self.evaluation_table = evaluation_table

    def _populate(self, model_group_ids, train_end_times, metrics):
        """Populate the distance table with the given model groups, times, and metrics

        Args:
            model_group_ids (list) Model group ids to include in the distance table
            train_end_times (list) Train end times to include in the table
            metrics (list) Metrics and metric params to include in the table. Each
                row should be a dict with keys:
                        'metric' (e.g. 'precision@')
                        'parameter' (e.g. '100_abs')
                All models should have the test_results.evaluations table populated
                for all given model group ids, train end times, and metric/param combos
        """
        # logger.debug("Populating data to distance table")
        # logger("Usando subset:", self.subset)
        # print("Linkeado correcto :)")
        for metric in metrics:
            self.db_engine.execute(
                """
                insert into {new_table}
                WITH first_evals AS (
                    SELECT *, row_number() OVER (
                        PARTITION BY model_id
                        ORDER BY evaluation_start_time ASC, evaluation_end_time ASC
                        ) AS eval_rn
                    FROM {eval_table}
                    WHERE metric='{metric}' AND parameter='{parameter}' AND subset_hash ='{sub}'
                ),
                metric_values AS (
                    SELECT
                        m.model_group_id,
                        m.train_end_time,
                        {metric_agg_fcn}(ev.stochastic_value) as value
                  FROM first_evals ev
                  JOIN triage_metadata.{models_table} m USING(model_id)
                  JOIN triage_metadata.model_groups mg USING(model_group_id)
                  WHERE m.model_group_id IN ({model_group_ids})
                        AND train_end_time in ({train_end_times})
                        AND ev.eval_rn = 1
                  GROUP BY model_group_id, train_end_time
                ),
                model_ranks AS (
                    SELECT
                        model_group_id,
                        train_end_time,
                        value,
                        row_number() OVER (
                            PARTITION BY train_end_time
                            ORDER BY value {metric_value_order}, RANDOM()
                        ) AS rank
                  FROM metric_values
                ),
                model_tols AS (
                  SELECT train_end_time, model_group_id,
                         rank,
                         value,
                         first_value(value) over (
                            partition by train_end_time
                            order by rank ASC
                        ) AS best_val
                  FROM model_ranks
                ),
                current_best_vals as (
                    SELECT
                        model_group_id,
                        train_end_time,
                        '{metric}',
                        '{parameter}',
                        value as raw_value,
                        best_val as best_case,
                        abs(value - best_val) dist_from_best_case
                    FROM model_tols
                )
                select
                    current_best_vals.*,
                    first_value(raw_value) over (
                        partition by model_group_id
                        order by train_end_time asc
                        rows between 1 following and unbounded following
                    ) raw_value_next_time,
                    first_value(dist_from_best_case) over (
                        partition by model_group_id
                        order by train_end_time asc
                        rows between 1 following and unbounded following
                    ) dist_from_best_case_next_time
                from current_best_vals
                order by train_end_time
            """.format(
                    model_group_ids=str_in_sql(model_group_ids),
                    train_end_times=str_in_sql(train_end_times),
                    models_table=self.models_table,
                    metric=metric["metric"],
                    parameter=metric["parameter"],
                    metric_value_order=sql_rank_order(metric["metric"]),
                    new_table=self.distance_table,
                    metric_agg_fcn=value_agg_funcs(metric["metric"])[self.agg_type],
                    sub = self.subset,
                    eval_table = self.evaluation_table
                )
            )

            

    def create_and_populate(
        self, model_group_ids, train_end_times, metrics, delete=True, create = True
    ):
        """Creates and populates the distance table with the
            given model groups, times, and metrics

        Args:
            model_group_ids (list) Model group ids to include in the distance table
            train_end_times (list) Train end times to include in the table
            metrics (list) Metrics and parameters to include in the table. Each
                row should be a dict with keys:
                        'metric' (e.g. 'precision@')
                        'parameter' (e.g. '100_abs')
                All models should have the test_results.evaluations table populated
                for all given model group ids, train end times, and metric/param combos
            delete (boolean, optional) Delete any previous version of the
                distance table if it exists
        """
        if delete:
            self._delete()
        if create and delete:
            self._create()
        self._populate(model_group_ids, train_end_times, metrics)

# -------------------------------------------------------------------------------------------------------------------------------------------------------
# -------------------------------------------------------------------------------------------------------------------------------------------------------
# -------------------------------------------------------------------------------------------------------------------------------------------------------
# Sobreescribimos el método que genera los plots del primer filtro de Audition para que use nuestra función que grafica


class MyBestDistancePlotter(BestDistancePlotter):
    def plot_all_best_dist(self, metric_filters, model_group_ids, train_end_times):
        """For each metric, plot the percentage of time that a model group is
        within X percentage points of the best-performing model group using that
        metric.

        Arguments:
            metric_filters (list) The metrics to plot. Each element should be
                a dict with the following keys:

                metric (string) -- model evaluation metric, such as 'precision@'
                parameter (string) -- model evaluation metric parameter,
                    such as '300_abs'
            model_group_ids (list) - Model group ids to include in the plot
            train_end_times (list) - Train end times to include in the plot

        """
        for metric_filter in metric_filters:
            logger.debug(
                "Building best distance plot for %s and %s",
                metric_filter,
                train_end_times,
            )
            df = self.generate_plot_data(
                metric=metric_filter["metric"],
                parameter=metric_filter["parameter"],
                model_group_ids=model_group_ids,
                train_end_times=train_end_times,
            )

            # set stable colors/styles by model type
            categories = np.unique(df['model_type'])
            if not self.colordict:
                self.colordict = category_colordict(categories, None)
            if not self.styledict:
                self.styledict = category_styledict(self.colordict, None)

            fig = plot_best_dist(
                metric=metric_filter["metric"],
                parameter=metric_filter["parameter"],
                df_best_dist=df,
                directory=self.directory,
                colordict=self.colordict,
                styledict=self.styledict,
            )
        return fig


def plot_best_dist(metric, parameter, df_best_dist, directory=None, **plt_format_args):
    """Generates a plot of the percentage of time that a model group is
    within X percentage points of the best-performing model group using a
    given metric. At each point in time that a set of model groups is
    evaluated, the performance of the best model is calculated and the
    difference in performace for all other models found relative to this.

    An (x,y) point for a given model group on the plot generated by this
    method means that across all of those tets sets, the model
    from that model group performed within X percentage points of the best
    model in y% of the test sets.

    The plot will contain a line for each given model group representing
    the cumulative percent of the time that the group is within Xpp of the
    best group for each value of X between 0 and 100. All groups ultimately
    reach (1,1) on this graph (as every model group must be within 100pp of
    the best model 100% of the time), and a model specification that always
    dominated the others in the experiment would start at (0,1) and remain
    at y=1 across the graph.

    Arguments:
        metric (string) -- model evaluation metric, such as 'precision@'
        parameter (string) -- model evaluation metric parameter, such as '300_abs'
        df_best_dist (pandas.DataFrame)
        **plt_format_args -- formatting arguments passed through to plot_cats()
    """
    cat_col = "model_type"
    plt_title = "Fraction of models X pp worse than best {} {}".format(
        metric, parameter
    )

    if directory:
        path_to_save = os.path.join(
            directory, f"distance_from_best_{metric}{parameter}.png"
        )
    else:
        path_to_save = None

    fig = plot_cats(
        frame=df_best_dist,
        x_col="distance",
        y_col="pct_of_time",
        cat_col=cat_col,
        title=plt_title,
        x_label="distance from best {}".format(metric),
        y_label="fraction of models",
        x_ticks=np.arange(0, 1.1, 0.1),
        path_to_save=path_to_save,
        **plt_format_args,
    )
    return fig
    