import argparse
from .common import prepare,verify
from .data import build_cache
from .train import main as train
from .evaluate import score_thresholds,main as evaluate


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','verify','train-cache','train','threshold-cache','score','evaluate']);a=p.parse_args()
    {'prepare':prepare,'verify':verify,'train-cache':lambda:build_cache('train_vm'),'train':train,'threshold-cache':lambda:build_cache('threshold'),'score':score_thresholds,'evaluate':evaluate}[a.command]()
