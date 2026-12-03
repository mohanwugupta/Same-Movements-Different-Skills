import csv
import json
from pathlib import Path
import stat
import tempfile
import unittest
from repro.common import ReproductionError
from repro.pseudonymize import pseudonymize, transform, token_pattern

class PseudonymizeTests(unittest.TestCase):
    def fixture(self, root):
        source=root/'source'
        ids=['a'*24,'b'*24]
        raw=source/'human/cohort';raw.mkdir(parents=True)
        for index,value in enumerate(ids):
            with (raw/(value+'_SESSION_2025-01-01_12h00.00.000.csv')).open('w',newline='') as f:
                w=csv.writer(f);w.writerow(['ID','rt','trialType','response'])
                w.writerow([value,'310.00000000000001','training',json.dumps({'id':value})])
        sim=source/'simulations/srn/cohort';sim.mkdir(parents=True)
        with (sim/'metrics.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['participant_id','loss','source_session'])
            for value in ids:w.writerow(['Rich_'+value+'_scale0.02','0.00000000000001',value+'_SESSION_2025-01-01_12h00.00.000.csv'])
        return source,ids

    def test_consistent_ids_embedded_references_and_numeric_values(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source,ids=self.fixture(root);mapping=root/'keys/participant-id-map.json';out=root/'output'
            result=pseudonymize(source,out,mapping,check_r=False)
            key=json.loads(mapping.read_text())['identifiers']
            self.assertEqual(result['files'],3)
            self.assertEqual(key[ids[0]],'P000001')
            self.assertEqual(key['Rich_'+ids[0]+'_scale0.02'],'Rich_P000001_scale0.02')
            for p in out.rglob('*'):
                if p.is_file():
                    for old in ids:self.assertNotIn(old,p.read_text());self.assertNotIn(old,str(p))
            with (out/'data/simulations/srn/cohort/metrics.csv').open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(rows[0]['loss'],'0.00000000000001')
            self.assertEqual(rows[0]['participant_id'],'Rich_P000001_scale0.02')
            self.assertEqual(stat.S_IMODE(mapping.stat().st_mode),0o600)
            self.assertFalse((out/'participant-id-map.json').exists())
            self.assertTrue(json.loads((out/'ID_REPLACEMENT_CHECKS.json').read_text())['numeric_fields_unchanged'])
            manifest=json.loads((out/'config/data_archives.json').read_text())
            self.assertEqual(sum(g['files'] for g in manifest['datasets']),3)
            self.assertIn(ids[0],sorted((source/'human/cohort').glob('*.csv'))[0].read_text())

    def test_key_reuse_is_identical_and_new_ids_require_new_mapping(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source,ids=self.fixture(root);mapping=root/'key.json'
            pseudonymize(source,root/'one',mapping,check_r=False);before=mapping.read_bytes()
            pseudonymize(source,root/'two',mapping,check_r=False)
            self.assertEqual(mapping.read_bytes(),before)
            for p in (root/'one').rglob('*.csv'):
                self.assertEqual(p.read_bytes(),(root/'two'/p.relative_to(root/'one')).read_bytes())
            (source/'human/new.csv').write_text('ID,rt\n'+'c'*24+',1\n')
            with self.assertRaises(ReproductionError):pseudonymize(source,root/'three',mapping,check_r=False)
            self.assertFalse((root/'three').exists())

    def test_refuses_mapping_in_output_or_overwriting_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source,_=self.fixture(root);out=root/'output'
            with self.assertRaises(ReproductionError):pseudonymize(source,out,out/'key.json',check_r=False)
            out.mkdir()
            with self.assertRaises(ReproductionError):pseudonymize(source,out,root/'key.json',check_r=False)

    def test_short_subject_label_does_not_change_condition_or_numeric_cells(self):
        mapping={'Maze':'P000001'};pattern=token_pattern(mapping)
        self.assertEqual(transform('Maze','trialType',mapping,pattern),'Maze')
        self.assertEqual(transform('1.0000000000000001','rt',mapping,pattern),'1.0000000000000001')
        self.assertEqual(transform('Maze','ID',mapping,pattern),'P000001')
        text='{"ID": "Maze", "rt": 310.00000000000001}'
        self.assertEqual(transform(text,'response',mapping,pattern),'{"ID": "P000001", "rt": 310.00000000000001}')

    def test_composite_run_ids_keep_both_python_and_R_sort_order(self):
        import shutil
        if not shutil.which('Rscript'):self.skipTest('Rscript unavailable')
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source,ids=self.fixture(root)
            pseudonymize(source,root/'out',root/'private-key.json',check_r=True)
            checks=json.loads((root/'out/ID_REPLACEMENT_CHECKS.json').read_text())
            self.assertTrue(checks['R_sort_order_checked'])
            self.assertTrue(checks['participant_sort_order_preserved'])

    def test_packaged_archive_is_deterministic_and_contains_only_data(self):
        import tarfile
        from repro.pseudonymize import package_data
        from repro.common import sha256
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source,_=self.fixture(root);mapping=root/'private-key.json'
            archives=[]
            for name in ['one','two']:
                output=root/name;pseudonymize(source,output,mapping,check_r=False)
                archive=package_data(output);archives.append(archive)
                spec=json.loads((output/'config/data_archives.json').read_text())
                self.assertEqual(spec['archive']['sha256'],sha256(archive))
                with tarfile.open(archive) as t:
                    self.assertEqual(len(t.getmembers()),3)
                    self.assertTrue(all(m.isfile() and m.name.startswith('data/') for m in t.getmembers()))
                    self.assertFalse(any('private' in m.name or 'map.json' in m.name for m in t.getmembers()))
            self.assertEqual(archives[0].read_bytes(),archives[1].read_bytes())
