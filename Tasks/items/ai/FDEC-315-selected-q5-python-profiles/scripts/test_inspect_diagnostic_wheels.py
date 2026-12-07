from pathlib import Path
import tempfile
import unittest
import zipfile
import inspect_diagnostic_wheels as check


class DiagnosticWheelTests(unittest.TestCase):
    def test_selected_identities_only_in_private_wheel(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'fixture-cp313-cp313-linux_x86_64.whl'
            identities = {'a' * 64, 'b' * 64, 'c' * 64}
            markers = b'\0'.join(check.TRACE)
            def write(data):
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr('fdemailclassifier/_native.test.so', data)
                    archive.writestr('fdemailclassifier/py.typed', b'')
            write(markers)
            check.inspect(path, 'default', identities)
            with self.assertRaises(ValueError):
                check.inspect(path, 'private', identities)
            write(markers + b''.join(item.encode() for item in identities))
            check.inspect(path, 'private', identities)
            with self.assertRaises(ValueError):
                check.inspect(path, 'default', identities)
            write(markers + b'_synthetic_self_test')
            with self.assertRaises(ValueError):
                check.inspect(path, 'default', identities)


if __name__ == '__main__':
    unittest.main()
