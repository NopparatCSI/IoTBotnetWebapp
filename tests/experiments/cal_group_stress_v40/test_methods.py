import copy
import unittest
import numpy as np
from src.diagnostics.cal_group_stress_v40.methods import (
    make_block,solve_block,solve_fold,constraint_counts,budget,real_search_calls)
from src.diagnostics.cal_group_stress_v40.audit import audit_block,audit_fold,descending_constraint_cuts


def ordinary_cut(scores):
    values=np.sort(scores);n=len(values);b=n//100
    return float(np.nextafter(values[n-b-1],np.inf))


def expanded_oracle(block):
    original=np.repeat(block.scores,block.counts);stress=[original]
    stress += [np.r_[original,np.repeat(score,int(count))] for score,count in zip(block.scores,block.counts)]
    individual=[]
    for values in stress:
        levels=np.unique(values)
        feasible=[float(np.nextafter(v,np.inf)) for v in levels if int(np.sum(values>=np.nextafter(v,np.inf)))<=len(values)//100]
        individual.append(min(feasible))
    return max(individual),individual


def grid(high=.9,tail_rows=10):
    n=1000;groups=np.arange(n);scores=np.r_[np.full(n-tail_rows,.1),np.full(tail_rows,high)]
    return [make_block(s,b,groups,scores) for s in ('A','B','C','D') for b in range(5)]


class SolverTests(unittest.TestCase):
    def test_tight_nominal_needs_stress_guard_and_all_ties_kept(self):
        b=grid()[0];result=solve_block(b)
        self.assertEqual(result['cut'],np.nextafter(.9,np.inf))
        audit=audit_block(b,result,np.arange(1003))
        self.assertEqual(len(audit['present_stress_binding_groups']),10)
        self.assertFalse(audit['nominal_binding']);self.assertEqual(audit['absent_stress_binding_count'],0)

    def test_slack_allows_degenerate_unchanged_candidate(self):
        blocks=grid(tail_rows=9);base=ordinary_cut(np.repeat(blocks[0].scores,blocks[0].counts))
        result=solve_fold(blocks,base);self.assertTrue(result['unchanged']);self.assertEqual(result['delta'],0)
        audit=audit_fold(blocks,np.arange(1003),result)
        self.assertEqual(audit['global_stress_block_constraints_checked'],20*1003)
        self.assertTrue(audit['blocks'][0]['nominal_binding']);self.assertEqual(audit['blocks'][0]['absent_stress_binding_count'],3)

    def test_one_extra_copy_is_whole_group_not_one_row(self):
        g=np.r_[np.zeros(994,int),np.ones(6,int)];s=np.where(g==0,.1,.9).astype(np.float64)
        b=make_block('A',0,g,s);base=float(np.nextafter(.1,np.inf))
        result=constraint_counts(b,base)
        self.assertTrue(result['nominal_pass']);self.assertFalse(result['feasible'])
        self.assertEqual(result['stress_FP'][1],12);self.assertEqual(solve_block(b)['cut'],np.nextafter(.9,np.inf))

    def test_expanded_rows_match_binary_and_descending_algorithms(self):
        for pattern in range(30):
            counts=np.array([901+pattern,40,30,20,9]);g=np.repeat(np.arange(5),counts)
            levels=np.array([0.,.2,.2,.7,1.]) if pattern%2 else np.array([.1,.3,.5,.8,1.])
            b=make_block('A',0,g,np.repeat(levels,counts).astype(np.float64))
            result=solve_block(b);expected,cuts=expanded_oracle(b)
            self.assertEqual(result['cut'].hex(),expected.hex())
            nominal,independent=descending_constraint_cuts(b)
            self.assertEqual(nominal.hex(),cuts[0].hex())
            np.testing.assert_array_equal(independent,cuts[1:]);audit_block(b,result,np.arange(7))

    def test_more_score_levels_and_exact_integer_budgets(self):
        for k in range(20):
            g=np.arange(1000+k);s=((g*7+k)%31/30).astype(np.float64)
            b=make_block('A',0,g,s);r=solve_block(b)
            nominal,stress=descending_constraint_cuts(b)
            self.assertEqual(r['cut'],max(nominal,float(stress.max())))
            self.assertEqual(r['nominal_budget'],(1000+k)//100)

    def test_support_999_rejected_before_stress_can_repair(self):
        b=make_block('A',0,np.zeros(999,int),np.zeros(999,dtype=np.float64))
        with self.assertRaises(ValueError):solve_block(b)
        with self.assertRaises(ValueError):constraint_counts(b,float(np.nextafter(0.,np.inf)))

    def test_support_1000_and_score_one_not_clipped(self):
        b=make_block('A',0,np.zeros(1000,int),np.ones(1000,dtype=np.float64))
        r=solve_block(b);self.assertGreater(r['cut'],1);self.assertEqual(r['nominal_FP'],0)
        self.assertTrue(constraint_counts(b,r['cut'])['feasible'])

    def test_zero_scores_positive_nextafter_and_ge_alert_rule(self):
        b=make_block('A',0,np.zeros(1000,int),np.zeros(1000,dtype=np.float64))
        self.assertEqual(constraint_counts(b,0.)['FP'],1000)
        self.assertEqual(solve_block(b)['cut'],np.nextafter(0.,np.inf))

    def test_feasibility_monotone_over_all_allowed_levels(self):
        b=grid()[0];values=[constraint_counts(b,float(np.nextafter(v,np.inf)))['feasible'] for v in np.unique(b.scores)]
        self.assertEqual(values,sorted(values));self.assertTrue(values[-1])

    def test_same_global_group_spans_source_and_block_with_different_mass(self):
        blocks=grid(tail_rows=9)
        g=np.r_[np.zeros(994,int),np.full(6,999,int)];s=np.where(g==999,.9,.1).astype(np.float64)
        blocks[7]=make_block('B',2,g,s)
        r=solve_fold(blocks,float(np.nextafter(.1,np.inf)));audit=audit_fold(blocks,np.arange(1003),r)
        self.assertEqual(r['cut'],np.nextafter(.9,np.inf))
        self.assertTrue(all(x['fold_cut_all_global_stresses_pass'] for x in audit['blocks']))

    def test_fold_maximum_and_all_binding_block_ties(self):
        blocks=grid();r=solve_fold(blocks,float(np.nextafter(.1,np.inf)))
        self.assertEqual(len(r['binding_blocks']),20);audit_fold(blocks,np.arange(1000),r)

    def test_incomplete_grid_or_group_outside_universe_rejected(self):
        with self.assertRaises(ValueError):solve_fold(grid()[:-1],0.)
        blocks=grid();r=solve_fold(blocks,0.)
        with self.assertRaises(ValueError):audit_fold(blocks,np.arange(999),r)
        with self.assertRaises(ValueError):audit_fold(blocks,np.array([1,1]),r)

    def test_candidate_cannot_be_below_true_nominal_baseline(self):
        b=grid()[0];nominal=ordinary_cut(np.repeat(b.scores,b.counts))
        self.assertGreaterEqual(solve_block(b)['cut'],nominal)
        with self.assertRaises(ArithmeticError):solve_fold(grid(),2.)

    def test_corrupted_cut_or_report_rejected_by_independent_audit(self):
        b=grid()[0];r=solve_block(b)
        for field,value in [('cut',.1),('nominal_FP',900),('rows',1001),('nominal_budget',11)]:
            bad=copy.deepcopy(r);bad[field]=value
            with self.assertRaises(ArithmeticError):audit_block(b,bad,np.arange(1000))

    def test_real_data_search_gate_stops_primary_and_independent_solver(self):
        b=make_block('A',0,np.arange(1000),np.zeros(1000,dtype=np.float64),provenance='frozen_CAL')
        before=real_search_calls()
        with self.assertRaises(RuntimeError):solve_block(b)
        with self.assertRaises(RuntimeError):descending_constraint_cuts(b)
        self.assertEqual(real_search_calls(),before)
        self.assertTrue(constraint_counts(b,float(np.nextafter(0.,np.inf)))['feasible'])

    def test_invalid_scores_groups_and_roles_rejected(self):
        for g,s in [(np.array([0,0]),np.array([.1,.2])),(np.array([-1]),np.array([.1])),(np.array([.5]),np.array([.1])),(np.array([0]),np.array([np.nan])),(np.array([0]),np.array([1.1])),(np.array([0]),np.array([.2],dtype=np.float32))]:
            with self.assertRaises(ValueError):make_block('A',0,g,s)
        with self.assertRaises(ValueError):make_block('A',True,np.array([0]),np.array([.1]))
        with self.assertRaises(ValueError):make_block('A',0,np.array([0]),np.array([.1]),provenance='EVAL')

    def test_budget_requires_integer_support(self):
        self.assertEqual(budget(1099),10)
        with self.assertRaises(ValueError):budget(1000.5)

    def test_new_support_updates_budget_across_integer_boundary(self):
        for n,feasible in ((1099,True),(1098,False)):
            g=np.arange(n);s=np.r_[np.full(n-10,.1),np.full(10,.9)].astype(np.float64)
            b=make_block('A',0,g,s)
            self.assertEqual(constraint_counts(b,float(np.nextafter(.1,np.inf)))['feasible'],feasible)

    def test_cross_source_group_score_conflict_rejected(self):
        blocks=grid();blocks[0]=make_block('A',0,np.arange(1000),np.zeros(1000,dtype=np.float64))
        with self.assertRaises(ValueError):solve_fold(blocks,0.)

if __name__=='__main__':unittest.main()
