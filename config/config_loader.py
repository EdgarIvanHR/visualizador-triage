import yaml
import os

def load_config(path="config/setting.yaml"):
    with open(path, "r") as f:
        template = f.read()
    expanded = os.path.expandvars(template)
    config = yaml.safe_load(expanded)

    # Cargar el translator específico del proyecto
    translator_path = config["experiment_translator_path"]

    with open(translator_path, "r") as f:
        translator_yaml = yaml.safe_load(f)

    translator_from_name_to_exp = translator_yaml["experiment_hash_traslator"]

    translator_from_exp_to_name = {
        v: k for k, v in translator_from_name_to_exp.items()
    }

    experiment_app_menu_options = [
        {"label": name, "value": exp_hash}
        for name, exp_hash in translator_from_name_to_exp.items()
    ]

    eval_table = f"{config['evaluation_table_schema']}.{config['evaluation_table_name']}"
    pred_table = f"{config['prediction_table_schema']}.{config['prediction_table_name']}"

    return {
        "evaluation_table": eval_table,
        "prediction_table": pred_table,
        "S3_path": config["S3_path"],
        "translator": translator_from_exp_to_name,
        "experiment_app_menu_options": experiment_app_menu_options,
        "data_base_role": config["data_base_role"],
        "width": config.get("width"),
    }

CONFIG = load_config()

