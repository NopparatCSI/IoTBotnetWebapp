from pathlib import Path
import unittest
from tools.build_document_views import rewrite,fix_table_separators,ROOT


class ReadingEditionTests(unittest.TestCase):
    def test_old_relative_root_link_uses_relocated_target(self):
        original=ROOT/'PLAN_TH.md';old=ROOT/'BENCHMARK_PROTOCOL_TH.md';target=ROOT/'docs/reading/protocols/BENCHMARK_PROTOCOL_TH.md'
        mapping={str(old.resolve()).casefold():target}
        result=rewrite('[protocol](./BENCHMARK_PROTOCOL_TH.md#scope)',original,mapping)
        self.assertIn(target.as_posix()+'#scope',result)
    def test_external_links_and_anchors_remain_unchanged(self):
        text='[external](https://example.com/a#b) [section](#scope)'
        self.assertEqual(rewrite(text,ROOT/'PLAN_TH.md',{}),text)
    def test_reference_definition_is_relocated(self):
        old=ROOT/'PLAN_TH.md';new=ROOT/'docs/reading/plans/PLAN_TH.md'
        result=rewrite('[plan]: '+old.as_posix(),ROOT/'README.md',{str(old.resolve()).casefold():new})
        self.assertEqual(result,'[plan]: '+new.as_posix())
    def test_extra_separator_column_does_not_change_data(self):
        text='| name | value |\n| --- | ---: | --- |\n| a | 42 |\n'
        result,n=fix_table_separators(text)
        self.assertEqual(n,1);self.assertIn('| a | 42 |',result)
        self.assertEqual(result.splitlines()[1].count('|'),3)
    def test_valid_table_and_fenced_examples_are_preserved(self):
        text='| a | b |\n| --- | --- |\n\n```text\n| a | b |\n| --- | --- | --- |\n```\n'
        self.assertEqual(fix_table_separators(text),(text,0))


if __name__=='__main__':unittest.main()
