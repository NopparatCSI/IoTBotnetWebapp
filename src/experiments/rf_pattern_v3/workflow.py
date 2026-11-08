"""Run the authorized nine-job experiment in ordered stages, with durable progress."""
import traceback
from src.common import write_json,read_json
from .common import OUT,verify,models_frozen
from .data import build_cache
from .train import main as train
from .evaluate import score_thresholds,main as evaluate


def main():
    verify()
    if (OUT/'numeric_completion.json').exists():raise FileExistsError('Numerical experiment complete; preserve it')
    steps=[('train_vm_features',lambda:build_cache('train_vm')),('fit_and_validation_select',lambda:models_frozen(verify()) if (OUT/'all_models_frozen.json').exists() else train()),
        ('threshold_features_after_model_freeze',lambda:build_cache('threshold')),('threshold_inference',score_thresholds),('development_evaluation',evaluate)]
    try:
        for stage,action in steps:
            write_json(OUT/'workflow_status.json',dict(status='running',stage=stage));action()
        write_json(OUT/'workflow_status.json',dict(status='numerical_complete',jobs=9,new_RF_models=18,test_inference=False))
    except Exception as e:
        write_json(OUT/'workflow_status.json',dict(status='failed',stage=stage,error_type=type(e).__name__,message=str(e)));raise


if __name__=='__main__':main()
