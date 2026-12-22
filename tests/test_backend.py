import unittest
from unittest.mock import patch

from port_please.backend import _address_parts, _process_label, Endpoint


class BackendUnitTests(unittest.TestCase):
    def test_address_tuple(self):
        self.assertEqual(_address_parts(("127.0.0.1", 8080)), ("127.0.0.1", 8080))

    def test_empty_address(self):
        self.assertEqual(_address_parts(None), ("", None))

    def test_endpoint_is_immutable(self):
        row = Endpoint(1, "python", "127.0.0.1", 8000, "", None, "TCP", "LISTEN")
        with self.assertRaises(Exception):
            row.pid = 2


if __name__ == "__main__":
    unittest.main()
