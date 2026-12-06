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
