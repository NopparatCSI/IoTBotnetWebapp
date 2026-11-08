import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from src.diagnostics.cal_source_transfer_v41.methods import (validate_frame,validate_pair,validate_groups,reproduce_block_cut,retained_cut,partition_metrics,verify_identities,paired_deltas)
from src.diagnostics.cal_source_transfer_v41.audit import audit_block,audit_partition,audit_deltas
from src.diagnostics.cal_source_transfer_v41.inputs import CALAccess
from src.diagnostics.cal_source_transfer_v41 import run
from src.diagnostics.cal_group_bootstrap_v39.storage import sha256
TEMP_ROOT=(run.ROOT/'tools/_runtime/cal_source_transfer_v41_tests').resolve()
assert TEMP_ROOT.is_relative_to((run.ROOT/'tools/_runtime').resolve())
TEMP_ROOT.mkdir(parents=True,exist_ok=True)

def frame(n=1000,source=0):
    blocks=np.repeat(np.arange(5),n);g=np.arange(5*n)+source*100000
    scores=np.tile(np.r_[np.full(10,.9),np.full(10,.5),np.full(n-20,.1)],5)
    return dict(classes=np.zeros(5*n,dtype=np.int64),devices=np.full(5*n,source,dtype=np.int64),file_id=np.full(5*n,source,dtype=np.int64),row_index=np.arange(5*n),group_id=g,blocks=blocks,scores=scores)

def small():
    f=frame(20);f['group_id'][20]=f['group_id'][0];f['scores'][20]=f['scores'][0];return f

def tag(rows,v):return [dict(version=v,fold_id='f',excluded_CAL_source='A',diagnostic_cut=.5,**r) for r in rows]

class ProtocolTests(unittest.TestCase):
    def test_rank_and_exact_boundary_greater_equal(self):
        s=np.r_[np.full(10,.9),np.full(10,.5),np.zeros(980)];r=reproduce_block_cut(s)
        self.assertEqual(r['budget'],10);self.assertEqual(r['diagnostic_cut'],np.nextafter(.5,np.inf));self.assertEqual(r['FP_at_reproduced_block_cut'],10);audit_block(s,r)
    def test_large_tie_can_leave_budget_unused(self):
        s=np.r_[np.full(20,.5),np.zeros(980)];r=reproduce_block_cut(s);self.assertEqual(r['FP_at_reproduced_block_cut'],0);audit_block(s,r)
    def test_score_one_cut_is_not_clipped(self):
        s=np.ones(1000);r=reproduce_block_cut(s);self.assertGreater(r['diagnostic_cut'],1);audit_block(s,r)
    def test_original_support_999_rejected_1000_accepted(self):
        with self.assertRaises(ValueError):reproduce_block_cut(np.zeros(999))
        self.assertEqual(reproduce_block_cut(np.zeros(1000))['budget'],10)
    def test_integer_budget_floors(self):
        self.assertEqual(reproduce_block_cut(np.zeros(1099))['budget'],10);self.assertEqual(reproduce_block_cut(np.zeros(1100))['budget'],11)
    def test_rank_matches_exhaustive_distinct_level_grid(self):
        for count in (1,9,10,11,50,999,1000):
            s=np.r_[np.full(count,.6),np.full(1000-count,.2)];r=reproduce_block_cut(s)
            expected=min(float(np.nextafter(v,np.inf)) for v in set(s) if np.count_nonzero(s>=np.nextafter(v,np.inf))<=10)
            self.assertEqual(r['diagnostic_cut'],expected);audit_block(s,r)
    def test_block_invalid_dtype_nan_range_rejected(self):
        for s in (np.zeros(1000,dtype=np.float32),np.full(1000,np.nan),np.full(1000,np.inf),np.full(1000,1.01)):
            with self.assertRaises(ValueError):reproduce_block_cut(s)
    def test_four_sources_and_source_exclusion(self):
        sources=list('ABCD');c={(s,b):.9 if s=='A' else .4 for s in sources for b in range(5)}
        self.assertEqual(retained_cut(c,'A',sources),.4);self.assertEqual(retained_cut(c,'B',sources),.9)
    def test_missing_block_duplicate_sources_unknown_excluded_rejected(self):
        c={(s,b):.4 for s in 'ABCD' for b in range(5)}
        for sources,e,values in [(['A','A','B','C'],'A',c),(list('ABCD'),'Z',c),(list('ABCD'),'A',{k:v for k,v in c.items() if k!=('D',4)})]:
            with self.assertRaises(ValueError):retained_cut(values,e,sources)
    def test_frame_requires_benign_and_five_blocks(self):
        for key,value in [('classes',np.ones(5000,dtype=np.int64)),('blocks',np.zeros(5000,dtype=np.int64)),('group_id',np.full(5000,-1,dtype=np.int64))]:
            f=frame();f[key]=value
            with self.assertRaises(ValueError):validate_frame(f)
    def test_frame_alignment_and_finite_scores(self):
        f=frame();validate_frame(f);f['row_index']=f['row_index'][:-1]
        with self.assertRaises(ValueError):validate_frame(f)
        f=frame();f['scores'][0]=np.nan
        with self.assertRaises(ValueError):validate_frame(f)
    def test_pair_metadata_mismatch(self):
        a=frame();b=copy.deepcopy(a);validate_pair(a,b);b['row_index'][0]+=1
        with self.assertRaises(ValueError):validate_pair(a,b)
    def test_group_scores_constant_across_source_and_block(self):
        a=small();b=frame(20,1);b['group_id'][0]=a['group_id'][0];validate_groups([a,b]);b['scores'][0]=.3
        with self.assertRaises(ValueError):validate_groups([a,b])
    def test_partition_all_specific_empty_shared_null_rates(self):
        a=small();rows=partition_metrics(a,np.array([],dtype=np.int64),.5);audit_partition(a,[],.5,rows)
        shared=next(r for r in rows if r['block']==-1 and r['stratum']=='shared');self.assertIsNone(shared['FPR']);self.assertIsNone(shared['pattern_FPR']);self.assertTrue(shared['empty'])
    def test_partition_all_shared_empty_specific(self):
        a=small();rows=partition_metrics(a,a['group_id'],.5);audit_partition(a,[a],.5,rows)
        self.assertEqual(next(r for r in rows if r['block']==-1 and r['stratum']=='source_specific')['N_rows'],0)
    def test_duplicate_group_once_per_source_and_per_block(self):
        a=small();rows=partition_metrics(a,a['group_id'][:1],.5);audit_partition(a,[{k:v[:1] for k,v in a.items()}],.5,rows)
        total=next(r for r in rows if r['block']==-1 and r['stratum']=='all');self.assertEqual(total['N_groups'],99)
        self.assertEqual(sum(r['N_groups'] for r in rows if r['block']>=0 and r['stratum']=='all'),100)
        shared=next(r for r in rows if r['block']==-1 and r['stratum']=='shared');self.assertEqual((shared['N_rows'],shared['N_groups'],shared['FP'],shared['pattern_FP']),(2,1,2,1))
    def test_partition_exact_score_at_cut_is_alert(self):
        a=small();r=partition_metrics(a,[],.9);self.assertEqual(next(x for x in r if x['block']==-1 and x['stratum']=='all')['FP'],50)
    def test_low_support_flags_999_and_1000(self):
        a=frame();remaining=a['group_id'][:999];r=partition_metrics(a,remaining,.5);self.assertTrue(next(x for x in r if x['block']==-1 and x['stratum']=='shared')['low_support'])
        r=partition_metrics(a,a['group_id'][:1000],.5);self.assertFalse(next(x for x in r if x['block']==-1 and x['stratum']=='shared')['low_support'])
    def test_weighted_FPR_identity_not_unweighted_mean(self):
        a=frame();r=partition_metrics(a,a['group_id'][:10],.5);verify_identities(r)
        allrow,shared,specific=[next(x for x in r if x['block']==-1 and x['stratum']==s) for s in ('all','shared','source_specific')]
        self.assertNotEqual(allrow['FPR'],(shared['FPR']+specific['FPR'])/2)
    def test_partition_missing_row_and_corrupt_identity_rejected(self):
        r=partition_metrics(small(),[],.5)
        with self.assertRaises(ValueError):verify_identities(r[:-1])
        r[0]['FP']+=1
        with self.assertRaises(ValueError):verify_identities(r)
    def test_paired_deltas_and_empty_null(self):
        r=partition_metrics(small(),[],.5);parts=tag(r,'V36')+tag(r,'V37');paired=paired_deltas(parts);audit_deltas(parts,paired)
        self.assertTrue(all(x['delta_FP']==0 for x in paired));self.assertTrue(any(x['delta_FPR'] is None for x in paired))
    def test_paired_missing_duplicate_and_support_mismatch_rejected(self):
        r=partition_metrics(small(),[],.5);parts=tag(r,'V36')+tag(r,'V37')
        for invalid in (parts[:-1],parts+[parts[0]]):
            with self.assertRaises(ValueError):paired_deltas(invalid)
        parts[-1]['N_rows']+=1
        with self.assertRaises(ValueError):paired_deltas(parts)
    def test_audit_detects_corrupted_partition_count_and_flag(self):
        a=small();r=partition_metrics(a,[],.5);r[0]['FP']+=1
        with self.assertRaises(ArithmeticError):audit_partition(a,[],.5,r)
        r=partition_metrics(a,[],.5);r[0]['low_support']=False
        with self.assertRaises(ArithmeticError):audit_partition(a,[],.5,r)
    def test_audit_detects_corrupted_rank_and_delta(self):
        s=np.zeros(1000);r=reproduce_block_cut(s);r['diagnostic_cut']=.2
        with self.assertRaises(ArithmeticError):audit_block(s,r)
        r=partition_metrics(small(),[],.5);parts=tag(r,'V36')+tag(r,'V37');paired=paired_deltas(parts);paired[0]['delta_FP']=1
        with self.assertRaises(ArithmeticError):audit_deltas(parts,paired)
    def test_reader_denies_EVAL_FIT_outer_and_traversal(self):
        for name in ('results/x/EVAL/scores.npz','results/x/FIT/scores.npz','results/outer4/CAL/scores.npz','../CAL/scores.npz','D:/CAL/scores.npz'):
            reader=CALAccess(Path('.'),{name:'unused'} if 'outer4' not in name else {})
            with self.assertRaises(ValueError):reader.npz(name,['scores'])
    def test_reader_checks_hash_and_keys_without_pickle(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as d:
            p=Path(d)/'results/x/CAL/scores.npz';p.parent.mkdir(parents=True);np.savez(p,scores=np.array([.5]));name=p.relative_to(d).as_posix()
            reader=CALAccess(d,{name:sha256(p)});self.assertEqual(reader.npz(name,['scores'])['scores'].tolist(),[.5])
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):reader.npz(name,['scores'])
    def test_output_directory_never_overwritten(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as d:
            p=Path(d)/'out';run.exclusive_directory(p);(p/'old').write_text('preserve')
            with self.assertRaises(FileExistsError):run.exclusive_directory(p)
            self.assertEqual((p/'old').read_text(),'preserve')
    def test_synthetic_complete_24_cases_and_120_blocks(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as directory:
            root=Path(directory);folds=[];frames={};oldblocks=[];oldcases=[];officials={v:[] for v in ('V36','V37')};full=float(np.nextafter(.8,np.inf));lower=float(np.nextafter(.5,np.inf))
            for fold in ('inner_00','inner_01','inner_02'):
                folds.append(dict(fold_id=fold,calibration_devices=list('ABCD'),evaluation_devices=['held']))
                for version in ('V36','V37'):
                    officials[version].append(dict(fold_id=fold,source_devices=list('ABCD'),threshold=full))
                    for j,source in enumerate('ABCD'):
                        a=frame(source=j)
                        if source=='A':a['scores'][:10]=.99;a['scores'][10:20]=.8
                        frames[version,fold,source]=a
                        for block in range(5):
                            bound=.8 if source=='A' and block==0 else .5
                            oldblocks.append(dict(version=version,fold_id=fold,source_device=source,block=block,rows=1000,budget=10,boundary=bound,diagnostic_cut=float(np.nextafter(bound,np.inf)),FP=10))
                        cut=lower if source=='A' else full;fp=60 if source=='A' else 50;worst=.02 if source=='A' else .01
                        oldcases.append(dict(version=version,fold_id=fold,held_device='held',excluded_CAL_source=source,remaining_CAL_sources=3,diagnostic_cut=cut,official_cut=full,cut_drop=full-cut,excluded_source_still_in_model_FIT=True,uses_outer_EVAL=False,selected_new_policy=False,excluded_CAL_FP=fp,excluded_CAL_FPR=fp/5000,excluded_CAL_pattern_FPR=fp/5000,excluded_CAL_worst_block_FPR=worst,exceeds_device_reference_limit=False,exceeds_block_reference_limit=False))
            contents={'results/cal_transfer_v38/source_CAL_block_summary.json':oldblocks,'results/cal_transfer_v38/CAL_leave_source_sensitivity.json':oldcases,'results/rf_benign_diversity_v36/cutoffs.json':officials['V36'],'results/rf_benign_coverage_v37/cutoffs.json':officials['V37']}
            for name,data in contents.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data))
            with patch.object(run,'ROOT',root):blocks,cases,parts,paired=run.compute({'plan':{'folds':folds}},frames)
            self.assertEqual((len(blocks),len(cases),len(parts),len(paired)),(120,24,432,216));audit_deltas(parts,paired)
            self.assertTrue(all(r['N_rows']==0 for r in parts if r['stratum']=='shared'))

if __name__=='__main__':unittest.main()
