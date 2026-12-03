"""Engineering checks; do not refit or alter scientific models."""
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from repro import reviewer as r
from repro.common import ROOT, ReproductionError, sha256

class ReviewerInterfaceTests(unittest.TestCase):
    def test_manifest_pins_scientific_sources_and_references(self):
        m=r.manifest()
        self.assertEqual(m['scientific_versions']['human_window'],'human-window-v2-2026-11-23')
        self.assertEqual(m['scientific_versions']['human_control'],'Prolific-38')
        for item in m['implementations']+m['references']:
            self.assertEqual(sha256(ROOT/item.get('path',item.get('reference'))),item['sha256'])
        self.assertEqual(len(m['references']),64)
        self.assertFalse(any('human' in x['stage'] and 'bootstrap' in x['reference'] for x in m['references']))

    def test_all_public_targets_have_inspection_plans(self):
        for command in r.COMMANDS:
            plan=r.plan(command)
            self.assertEqual(plan['command'],command)
            self.assertIn('environments',plan)
            self.assertIn('limitations',plan)
        self.assertTrue(r.plan('reproduce-all')['training'])
        self.assertFalse(r.plan('reproduce')['training'])
        self.assertTrue(r.plan('export-archived')['archived_export'])

    def test_verify_cannot_accept_copied_reference_without_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ReproductionError,'Missing computation receipt'):
                r.verify(Path(folder))

    def test_input_signature_changes_with_source_or_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'config').mkdir();(root/'data').mkdir()
            for name in ['study.json','release_manifest.json']:(root/'config'/name).write_text('{}')
            (root/'producer.R').write_text('original');(root/'data/a.csv').write_text('x\n1\n')
            spec={'sources':['producer.R'],'inputs':['data'],'outputs':[]}
            with patch.object(r,'ROOT',root),patch.dict(r.STAGES,{'dummy':spec}):
                first=r.stage_signature('dummy',root)
                (root/'data/a.csv').write_text('x\n2\n')
                self.assertNotEqual(first,r.stage_signature('dummy',root))
                (root/'data/a.csv').write_text('x\n1\n');(root/'producer.R').write_text('changed')
                self.assertNotEqual(first,r.stage_signature('dummy',root))

    def test_archive_path_traversal_is_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'config').mkdir();b=root/'build';b.mkdir()
            archive=root/'bad.tar.gz'
            with tarfile.open(archive,'w:gz') as t:
                info=tarfile.TarInfo('../escape');info.size=1;t.addfile(info,io.BytesIO(b'x'))
            (root/'config/data_archives.json').write_text(json.dumps({'archive':{'sha256':sha256(archive)},'datasets':[]}))
            with patch.object(r,'ROOT',root),self.assertRaisesRegex(ReproductionError,'Unsafe archive'):
                r.data(b,archive)
            self.assertFalse((root/'escape').exists())

    def test_archive_checksum_precedes_install(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'config').mkdir();b=root/'build';b.mkdir();a=root/'bad';a.write_text('bad')
            (root/'config/data_archives.json').write_text(json.dumps({'archive':{'sha256':'wrong'},'datasets':[]}))
            with patch.object(r,'ROOT',root),self.assertRaisesRegex(ReproductionError,'checksum'):
                r.data(b,a)
            self.assertFalse((b/'data-staging').exists())

    def test_figure_one_does_not_export_instead_of_regenerate(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(r.main(['figure-1','--build',folder]),2)
            self.assertTrue((Path(folder)/'status/figure-1-blocked.json').exists())
            self.assertFalse((Path(folder)/'figures').exists())

    def test_code_only_candidate_excludes_private_inputs(self):
        from repro.reviewer_release import candidate
        with tempfile.TemporaryDirectory() as folder:
            candidate(Path(folder));p=Path(folder)/'public-candidate'
            self.assertFalse(list((p/'data').rglob('*.csv')))
            self.assertFalse((p/'results').exists())
            self.assertFalse((p/'archives/private').exists())
            self.assertFalse((p/'SOURCE_BASELINE.json').exists())
            self.assertTrue((p/'repro/r_runner.py').exists())
            self.assertFalse((p/'repro/legacy.py').exists())
            self.assertFalse((p/'repro/cli.py').exists())
            self.assertFalse((p/'analysis/legacy').exists())
            self.assertFalse((p/'provenance').exists())
            self.assertFalse((p/'.private').exists())
            self.assertFalse(list(p.rglob('*PROVENANCE_AUDIT*')))
            self.assertFalse(json.loads((p/'PUBLIC_CANDIDATE.json').read_text())['published'])

class OriginalTrainingSmokeTests(unittest.TestCase):
    def test_original_sweep_training_is_finite_and_seed_repeatable(self):
        import numpy as np
        from srn import param_landscape as p
        args=(.02,2.,0,p.CONTEXT_A_B_ENCODINGS,p.FIXED_SEQUENCE,p.VOCAB_SIZE,6,.005)
        first=p._run_single_point(*args)
        second=p._run_single_point(*args)
        self.assertTrue(first)
        self.assertTrue(np.isfinite(first['final_loss']))
        self.assertEqual(first.keys(),second.keys())
        for name in first:
            if isinstance(first[name],(str,bool)):
                self.assertEqual(first[name],second[name])
            else:
                np.testing.assert_allclose(first[name],second[name],atol=0,rtol=0,equal_nan=True)

class ReferenceIntegrityTests(unittest.TestCase):
    def test_changed_canonical_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);b=root/'build';(b/'receipts').mkdir(parents=True)
            (root/'reference.csv').write_text('x\n2\n');(b/'output.csv').write_text('x\n1\n')
            inputs={'training_input_root':str(root)}
            (b/'receipts/human.json').write_text(json.dumps({'inputs':inputs,'outputs':{'output.csv':sha256(b/'output.csv')}}))
            manifest={'implementations':[],'references':[{'stage':'human-behavior','reference':'reference.csv','generated':'output.csv','sha256':'original-checksum','atol':1e-12,'rtol':1e-10}]}
            with patch.object(r,'ROOT',root),patch.object(r,'manifest',return_value=manifest),patch.object(r,'stage_signature',return_value=inputs):
                with self.assertRaisesRegex(ReproductionError,'reference checksum'):
                    r.verify(b)

class TrainingInputRoutingTests(unittest.TestCase):
    def test_reproduce_all_analyzes_new_training_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            b=Path(folder)
            def train(build):
                out=build/'simulations';out.mkdir();(out/'new-run-marker').write_text('fresh')
            def analyze(build,name,input_root):
                self.assertEqual(input_root,build/'simulations')
                self.assertTrue((input_root/'new-run-marker').exists())
            with patch.object(r,'data'),patch('repro.versions.source_versions'),patch('repro.stages.simulations',side_effect=train) as training,patch.object(r,'stage',side_effect=analyze) as stages,patch.object(r,'verify'):
                self.assertEqual(r.main(['reproduce-all','--build',folder]),0)
                training.assert_called_once()
                self.assertEqual(stages.call_count,len(r.STAGES))

class SimulationDataPathTests(unittest.TestCase):
    def test_input_archive_installs_simulations_under_data(self):
        import hashlib
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'config').mkdir();b=root/'build';b.mkdir()
            archive=root/'inputs.tar.gz';payload=b'loss\n0.5\n'
            with tarfile.open(archive,'w:gz') as t:
                info=tarfile.TarInfo('results/archived/srn/maze/training_results.csv')
                info.size=len(payload);t.addfile(info,io.BytesIO(payload))
            relative='data/simulations/srn/maze/training_results.csv'
            digest=hashlib.sha256((relative+hashlib.sha256(payload).hexdigest()).encode()).hexdigest()
            spec={'archive':{'sha256':sha256(archive),'path_mapping':{'results/archived/':'data/simulations/'}},'datasets':[{'id':'simulation','patterns':['data/simulations/**/*.csv'],'files':1,'tree_sha256':digest}]}
            (root/'config/data_archives.json').write_text(json.dumps(spec))
            with patch.object(r,'ROOT',root):r.data(b,archive)
            self.assertEqual((root/relative).read_bytes(),payload)
            self.assertFalse((root/'results').exists())

    def test_simulation_signature_reads_newly_trained_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);fresh=root/'new-training';(root/'config').mkdir()
            for name in ['study.json','release_manifest.json']:(root/'config'/name).write_text('{}')
            (root/'producer.R').write_text('original')
            relative='data/simulations/srn/a.csv'
            for base,value in [(root,'saved'),(fresh,'new')]:
                p=base/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value)
            spec={'sources':['producer.R'],'inputs':['data/simulations/srn'],'outputs':[]}
            with patch.object(r,'ROOT',root),patch.dict(r.STAGES,{'dummy':spec}):
                signature=r.stage_signature('dummy',fresh)
            self.assertEqual(signature[relative],sha256(fresh/relative))
            self.assertNotEqual(signature[relative],sha256(root/relative))
