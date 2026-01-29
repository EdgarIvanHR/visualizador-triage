from triage.component.audition import Auditioner
from modulos.triage_modificado.audition.distance_from_best import MyDistanceFromBestTable, MyBestDistancePlotter
from modulos.triage_modificado.audition.model_group_performance import MyModelGroupPerformancePlotter


# from triage.component.audition.distance_from_best import DistanceFromBestTable , BestDistancePlotter   <- usamos sel mío 
from triage.component.audition.thresholding import model_groups_filter, ModelGroupThresholder
from triage.component.audition.regrets import SelectionRulePicker, SelectionRulePlotter
from triage.component.audition.selection_rule_performance import SelectionRulePerformancePlotter
# from triage.component.audition.model_group_performance import ModelGroupPerformancePlotter      <- usamos el mío
from triage.component.audition.selection_rule_grid import make_selection_rule_grid
from triage.component.audition.pre_audition import PreAudition


class MyAuditioner(Auditioner):
    def __init__(
        self,
        db_engine,
        model_group_ids,
        train_end_times,
        initial_metric_filters,
        models_table=None,
        distance_table=None,
        directory=None,
        agg_type='worst',
        baseline_model_group_ids=None,
        subset = '',
        evaluation_table = 'test_results.evaluations',
        delete_distance_table = True,
        create_distance_table = True
    ):
        self.metric_filters = initial_metric_filters
        self.subset = subset
        self.evaluation_table = evaluation_table
        # wether or not delete the existing distance table
        self.delete_distance_table = delete_distance_table
        self.create_distance_table = create_distance_table
        # sort the train end times so we can reliably pick off the last time later
        self.train_end_times = sorted(train_end_times)
        self.directory = directory
        models_table = models_table or "models"
        distance_table = distance_table or "best_distance"
        self.distance_from_best_table = MyDistanceFromBestTable(
            db_engine=db_engine,
            models_table=models_table,
            distance_table=distance_table,
            agg_type=agg_type,
            subset = self.subset,
            evaluation_table = self.evaluation_table
        )
        self.best_distance_plotter = MyBestDistancePlotter(
            self.distance_from_best_table, self.directory
        )

        if baseline_model_group_ids:
            self.baseline_model_groups = model_groups_filter(
                train_end_times=train_end_times,
                initial_model_group_ids=baseline_model_group_ids,
                models_table=models_table,
                db_engine=db_engine,
            )
        else:
            self.baseline_model_groups = set([])

        self.first_pass_model_groups = model_groups_filter(
            train_end_times=train_end_times,
            initial_model_group_ids=model_group_ids,
            models_table=models_table,
            db_engine=db_engine,
        )

        self.model_group_thresholder = ModelGroupThresholder(
            distance_from_best_table=self.distance_from_best_table,
            train_end_times=train_end_times,
            initial_model_group_ids=self.first_pass_model_groups,
            initial_metric_filters=initial_metric_filters,
        )
        self.model_group_performance_plotter = MyModelGroupPerformancePlotter(
            self.distance_from_best_table, self.directory
        )

        self.selection_rule_picker = SelectionRulePicker(self.distance_from_best_table)
        self.selection_rule_plotter = SelectionRulePlotter(
            self.selection_rule_picker, self.directory
        )
        self.selection_rule_performance_plotter = SelectionRulePerformancePlotter(
            self.selection_rule_picker, directory
        )

        # note we populate the distance from best table using both the
        # baseline and candidate model groups
        self.distance_from_best_table.create_and_populate(
            self.first_pass_model_groups | self.baseline_model_groups, 
            self.train_end_times, 
            self.metrics,
            self.delete_distance_table,
            self.create_distance_table
        )
        self.results_for_rule = {}

    def plot_model_groups(self):
        """Display model group plots, one of the below for each configured metric.

        1. A cumulative plot showing the effect of different worse-than-best
        thresholds for the given metric across the thresholded model groups.

        2. A performance-over-time plot showing the value for the given
        metric over time for each thresholded model group
        """
        # logger.debug("Showing best distance plots for all metrics")
        thresholded_model_group_ids = self.thresholded_model_group_ids
        if len(thresholded_model_group_ids) == 0:
            logger.warning(
                "Zero model group ids found that passed configured thresholds. "
                "Nothing to plot"
            )
            return
        fig1 =self.best_distance_plotter.plot_all_best_dist(
            self.metrics, 
            thresholded_model_group_ids | self.baseline_model_groups, 
            self.train_end_times
        )
        # logger.debug("Showing model group performance plots for all metrics")
        fig2 = self.model_group_performance_plotter.plot_all(
            metric_filters=self.metric_filters,
            model_group_ids=thresholded_model_group_ids | self.baseline_model_groups,
            train_end_times=self.train_end_times,
        )
        return [fig1, fig2]

