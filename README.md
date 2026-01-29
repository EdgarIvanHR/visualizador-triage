# Post-modeling Dashboard Triage

<p align="center">
  <img src="assets/gift_demo.gif" width="750" alt="Dashboard demo">
</p>

This project aims to develop a visual dashboard application that uses the results from Triage post-modeling to explore and identify the best models according to several metrics.

If you have a typical Triage structure and have already run one or more experiments, you can clone this repository and follow the Steps below to implement this app as a tool in your analysis.

## Steps to Run the App

1. Establish a database connection.

	The connection to the database is handled using SQLAlchemy; therefore, you must set the credentials in an .envrc file as environment variables.

2. Create a virtual environment.

	You must create a Python environment to run the application. And we recommend installing the following libraries manually:

	`bash pip install triage==5.5.1`

	`pip install "Flask>=2.0,<3.2" `

	`pip install dash==3.1.1`

	`pip install dash-bootstrap-components==2.0.3`

3. Configure a `.secrets` file with the following arguments:


```
# DB info
export PGUSER=
export PGHOST=
export PGPASSWORD=
export PGPORT=5432
export PGDATABASE=

# Triage info
export TRIAGEUSER=
export TRIAGEPASSWORD=

# Dash info
export EVAL_SCHEMA=test_results
export EVAL_TABLE=evaluations

export PRED_SCHEMA=test_results
export PRED_TABLE=predictions

export S3_PATH=

export TRANSLATOR_PATH="config/translators/hutchi.yaml"

export WIDTH=6
```

- evaluation_table_schema: The name of the schema that contains the evaluations table. If you haven't created any evaluations other than those from Triage, the default name should be "test_results".

- evaluation_table_name: The name of the evaluations table. If you haven't created any evaluations other than those from Triage, the default name should be "evaluations".

- S3_path: The path to your cloud storage. This is only required if you want to run the models application.

- experiment_hash_translator: In this section, you must specify the hash of any experiment you want to include in the application.

4. Run the application.

	- To run the experiment evaluation: 

	```
	python -m apps.experiment_evaluation.app
	```

	- To run one or more models evaluations: 

	```
	python -m apps.models_evaluation.app
	```

5. Establish an SSH tunnel

Depending on where the application is running, you may need to establish an SSH connection.

In the default configuration, the following ports are used:

- experiment_evaluation.app runs on port 8050: 

	`ssh -i ~/.ssh/id_rsa -NL localhost:8050:localhost:8050 user@bastion.egobiernoytp.io`

- models_evaluation.app runs on port 8051:

	`ssh -i ~/.ssh/id_rsa -NL localhost:8051:localhost:8051 user@bastion.egobiernoytp.io`

## Modules

The module  structure is as follows:

- `modified_trige`: Some Trige modules had to be modified in some way to generate the results and load the graphs into Plotly.

- `table_generator`: Contains the module with the queries to generate the model evaluations.
To see how to use it, see the Generación_evaluaciones.ipynb notebook.

- `experiment_evaluation_graphics`: Contains the module to generate the experiment evaluation graphs.
To see the types of graphs and their use, see the Graficos_evaluacion_experimentos.ipynb notebook.

- `models_evaluation_graphics`: Contains the module to generate the model evaluation graphs.
To see the types of graphs and their use, see the Graficos_evaluacion_modelos.ipynb notebook.


## Apps

The "apps" folder contains the two apps designed to visualize the results of experiments and models, respectively.

These apps are built with Dash and utilize the experiment_evaluation_graphics and models_evaluation_graphics modules.

## Considerations for the Experiments App

If you use an evaluation table other than the default Triage table, make sure it includes at least the following fields, depending on what you want to visualize:

  | **Model Performance** | **Sizes and the Number of Positive Labels** | **Audition or Regret Analysis** |
|------------------------|---------------------------------------------|----------------------------------|
| model_id              | num_positive_labels                        | best_value                       |
| evaluation_start_time  | num_labeled_examples                       | worst_value                      |
| evaluation_end_time    |                                             |                                  |
| metric                |                                             |                                  |
| parameter             |                                             |                                  |
| stochastic_value       |                                             |                                  |
| subset                |                                             |                                  |

- The subset field must exist, but if your experiment does not include any subsets, it can contain empty strings ("") instead of null values, similar to the test_results.evaluations table when no subset is used.
