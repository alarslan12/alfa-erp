import unittest
from alfa_hatalar import ErrorReporter, native_crash_kind, operational_reason

class ErrorDiagnosticsTests(unittest.TestCase):
    def test_native_code_is_allowlisted(self):
        self.assertEqual(native_crash_kind('Windows fatal exception: code 0x80040155'), 'NativeCrash_COMInterfaceNotRegistered')
        self.assertEqual(native_crash_kind('Windows fatal exception: access violation'), 'NativeCrash_AccessViolation')
        self.assertEqual(native_crash_kind('Windows fatal exception: code 0x12345678 secret'), 'NativeCrash')

    def test_progress_rejection_reason_is_not_raw_message(self):
        self.assertEqual(operational_reason('RejectedWrite_progress',422,'Hazırlanan/kolilenen adet sınır dışında'),'CountBounds')
        self.assertEqual(operational_reason('RejectedWrite_progress',422,'customer detail'),'')
        self.assertEqual(operational_reason('RejectedWrite_progress',409,'Hazırlanan/kolilenen adet sınır dışında'),'')

    def test_report_wake_queue_is_bounded(self):
        reporter=ErrorReporter('test','staff')
        for _ in range(100):reporter._wake('queued')
        self.assertEqual(reporter.queue.qsize(),1)
        reporter.stop()

    def test_coalesced_wake_drains_files_even_if_original_path_missing(self):
        import tempfile
        import json
        from unittest.mock import Mock
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            client=Mock(paired=True,uid='test')
            reporter=ErrorReporter('test','staff',device_provider=lambda:client,data_dir=folder)
            reporter.directory.mkdir(parents=True)
            for n in range(2):
                (reporter.directory/f'error_{n}.json').write_text(json.dumps({'id':str(n)}),encoding='utf-8')
            def send(data,**kwargs):
                if data['id']=='1':reporter.stop()
            client.send_error_report.side_effect=send
            reporter._wake('already-sent.json')
            reporter._sender()
            self.assertEqual(client.send_error_report.call_count,2)
            self.assertEqual(list(reporter.directory.glob('error_*.json')),[])
