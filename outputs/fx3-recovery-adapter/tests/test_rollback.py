"""Exercise the offline rollback CLI with small synthetic regular files."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from fx3_recovery import __main__ as cli, engine
from fx3_recovery.capture import PrivateDirectory
from fx3_recovery.files import allocate_test_run_dir, encode


RUN = allocate_test_run_dir('work/_scratch', 'rollback-tests', __name__, sys.argv)
SOURCE = b'synthetic original backup\x00\xff\n'
CANDIDATE = b'synthetic changed  backup\x00\xff\n'


class RollbackTests(unittest.TestCase):
    def setUp(self):
        self.case = RUN / self._testMethodName
        self.bundle = self.case / 'bundle'
        self.bundle.mkdir(mode=0o700, parents=True)
        self.source = self.bundle / 'source.p1'
        self.source.write_bytes(SOURCE)
        self.candidate = self.bundle / 'candidate.p1'
        self.candidate.write_bytes(CANDIDATE)
        self.current = self.case / 'current.p1'
        self.current.write_bytes(CANDIDATE)

        source_sha = sha256(SOURCE).hexdigest()
        # Substitute only the P1 fingerprint and derivative inspection with
        # fixtures. Bundle loading, file gates, hashing and I/O all run for real.
        self.enterContext(patch.dict(engine.REFERENCE_IMAGES, {source_sha: 'synthetic-reference'}))
        self.enterContext(patch.object(engine, 'inspect_image', return_value={'synthetic': True}))
        self.enterContext(patch.object(engine, 'verify_derivative', return_value={'spans': []}))
        self.manifest = {
            'schema': 'fx3-offline-recovery-bundle-v1', 'tool_version': '0.1.0',
            'model': 'ILME-FX3', 'intended_body_firmware': '7.02', 'profile': engine.PROFILE,
            'binding': engine.binding('reference', SOURCE, None), 'image_bytes': len(SOURCE),
            'source_sha256': source_sha, 'candidate_sha256': sha256(CANDIDATE).hexdigest(),
            'inspection': {'synthetic': True}, 'transformation': {'spans': []},
            'flashable': False, 'hardware_validated': False, 'current_body_p1_identity_verified': False,
            'contains_HEVC_feature_patch': False, 'complete_DAT_builder_or_camera_transport': False,
        }
        self.write_manifest()

    def write_manifest(self, **changes):
        (self.bundle / 'manifest.json').write_bytes(encode({**self.manifest, **changes}))

    def run_rollback(self, destination, current=None):
        stdout = StringIO()
        argv = ['fx3_recovery', 'rollback', '--bundle', str(self.bundle),
                '--input', str(current if current is not None else self.current), '--out', str(destination)]
        with patch.object(sys, 'argv', argv), redirect_stdout(stdout):
            code = cli.main()
        return code, json.loads(stdout.getvalue())

    def assert_rejected(self, destination, reason, current=None):
        code, report = self.run_rollback(destination, current)
        self.assertEqual((code, report.get('status')), (2, 'REJECTED'), report)
        self.assertIn(reason, report['error'])
        self.assertFalse((destination / 'receipt.json').exists())

    def test_exact_disk_readback_for_original_and_candidate(self):
        for current, expected_state in ((self.source, 'ORIGINAL'), (self.current, 'CANDIDATE')):
            with self.subTest(state=expected_state):
                out = self.case / expected_state
                code, receipt = self.run_rollback(out, current)
                restored = (out / 'restored.p1').read_bytes()
                self.assertEqual(code, 0, receipt)
                self.assertEqual(receipt, json.loads((out / 'receipt.json').read_bytes()))
                self.assertEqual(receipt['input_state'], expected_state)
                self.assertEqual(restored, SOURCE)
                self.assertEqual(receipt['restored_sha256'], sha256(restored).hexdigest())
                self.assertEqual(receipt['restored_bytes'], len(restored))
                self.assertEqual(receipt['status'], 'VERIFIED_LOCAL_FILE_RESTORE_ONLY')
                self.assertIs(receipt['byte_identical_to_backup'], True)
                self.assertIs(receipt['camera_restore_proven'], False)
                self.assertIs(receipt['camera_cold_boot_verified'], False)
                self.assertIs(receipt['flashable'], False)
        self.assertEqual(self.source.read_bytes(), SOURCE)
        self.assertEqual(self.current.read_bytes(), CANDIDATE)

    def test_wrong_model_or_version_rejected_before_restoration(self):
        for field, value, reason in (
            ('model', 'ILME-FX6', 'bundle model differs'),
            ('intended_body_firmware', '2.05', 'bundle firmware version differs'),
        ):
            with self.subTest(field=field):
                self.write_manifest(**{field: value})
                out = self.case / field
                self.assert_rejected(out, reason)
                self.assertFalse(out.exists())

    def test_truncated_or_corrupt_backup_rejected_before_restoration(self):
        cases = (
            (self.source, SOURCE, 'original'),
            (self.candidate, CANDIDATE, 'candidate'),
        )
        for path, original, label in cases:
            for damage, data, reason in (
                ('truncated', original[:-1], 'bundle image size differs'),
                ('corrupt', b'X' + original[1:], 'bundle image hash differs'),
            ):
                with self.subTest(file=label, damage=damage):
                    path.write_bytes(data)
                    out = self.case / f'{label}-{damage}'
                    self.assert_rejected(out, reason)
                    self.assertFalse(out.exists())
                    path.write_bytes(original)

    def test_readback_faults_leave_partial_file_without_success_receipt(self):
        put = PrivateDirectory.put
        for damage, bad_bytes, reason in (
            ('short-write', SOURCE[:-1], 'restored file size differs'),
            ('bit-flip', bytes([SOURCE[0] ^ 1]) + SOURCE[1:], 'restored file readback differs'),
        ):
            with self.subTest(damage=damage):
                def damaged_write(directory, name, data):
                    put(directory, name, bad_bytes if name == 'restored.p1' else data)

                out = self.case / damage
                with patch.object(PrivateDirectory, 'put', damaged_write):
                    self.assert_rejected(out, reason)
                self.assertEqual((out / 'restored.p1').read_bytes(), bad_bytes)
        self.assertEqual(self.source.read_bytes(), SOURCE)
        self.assertEqual(self.current.read_bytes(), CANDIDATE)

    def test_existing_paths_and_unknown_input_rejected(self):
        for destination in (self.source, self.current, self.bundle):
            with self.subTest(destination=destination):
                self.assert_rejected(destination, 'File exists')
        unknown = self.case / 'unknown.p1'
        unknown.write_bytes(CANDIDATE[:-1])
        out = self.case / 'new-output'
        self.assert_rejected(out, 'unknown or mixed image', unknown)
        self.assertFalse(out.exists())
        self.assertEqual(self.source.read_bytes(), SOURCE)
        self.assertEqual(self.current.read_bytes(), CANDIDATE)

    def test_input_symlink_hardlink_and_fifo_rejected(self):
        symlink, hardlink, fifo = (self.case / name for name in ('symlink', 'hardlink', 'fifo'))
        symlink.symlink_to(self.current)
        os.link(self.current, hardlink)
        os.mkfifo(fifo)
        for path, reason in ((symlink, 'symlink rejected'), (hardlink, 'single-link regular file'),
                             (fifo, 'single-link regular file')):
            with self.subTest(path=path):
                out = self.case / f'out-{path.name}'
                self.assert_rejected(out, reason, path)
                self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()
