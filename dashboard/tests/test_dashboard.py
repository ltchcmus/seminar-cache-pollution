import csv
import gzip
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from dashboard.adapter import ROOT, artifact, fixture, keys, playground, sample, within
from dashboard.runtime import Runtime, OPERATIONS
from dashboard.server import DashboardServer, Handler


class PolicyTest(unittest.TestCase):
    def replay(self, preset):
        return playground(dict(fixture(preset), policies=["lru_all", "lru_twohit", "lfu_all"]))

    def test_original_fixture(self):
        rows = self.replay("original")["steps"]
        self.assertEqual(len(rows), 10)
        self.assertEqual([s["misses"] for s in rows[-1]["policies"].values()], [6, 6, 5])
        self.assertEqual(rows[0]["policies"]["lru_twohit"]["ghost_keys"], ["a"])

    def test_counterexample(self):
        rows = self.replay("counterexample")["steps"]
        self.assertEqual([s["misses"] for s in rows[-1]["policies"].values()], [2, 8, 2])
        self.assertTrue(rows[-1]["policies"]["lfu_all"]["frequency_groups"])

    def test_invalid_custom_settings(self):
        with self.assertRaises(ValueError):
            playground(dict(sequence="a", size=1024, budget=True, policies=["lru_all"]))
        with self.assertRaises(ValueError):
            playground(dict(sequence="a", size=1024, budget=2500, policies=["lru_all", "lru_all"]))
        with self.assertRaises(ValueError):
            keys("abc\0")
        with self.assertRaises(ValueError):
            keys("x " * 121)


class ArtifactTest(unittest.TestCase):
    def test_traversal_and_confidential_paths(self):
        for name in ("../outside", "C:/Windows/win.ini", "raw\\..\\secret", ".env", "raw/.git/config", "/root"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                within(ROOT, name)
        with self.assertRaises(ValueError):
            artifact(ROOT, "README.md")

    def test_compressed_records_pagination(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "raw.jsonl.gz"
            with gzip.open(f, "wt", encoding="utf8") as out:
                out.writelines(json.dumps({"i": i}) + "\n" for i in range(150))
            self.assertEqual(sample(f, 46, 2), [{"i": 46}, {"i": 47}])

    def test_table_filters_before_pagination(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "source.csv"
            with file.open("w", encoding="utf8", newline="") as out:
                writer = csv.writer(out)
                writer.writerows([["layer","median"],["db",""],["sim","3"],["db","0"],["db","2"]])
            page = Handler.table(file, {"layer": "db"}, 1, 1)
            self.assertEqual(page, {"rows":[{"layer":"db","median":"0"}],"offset":1,"more":True})


class JobTest(unittest.TestCase):
    def setUp(self):
        self.rt = Runtime()

    def test_official_is_not_an_execution_operation(self):
        self.assertNotIn("official", OPERATIONS)
        with self.assertRaises(ValueError):
            self.rt.submit("official")
        cli = self.rt.command("dry-run", None, self.rt.runs)
        self.assertIn("--dry-run",cli)
        for kind in ("pilot", "development"):
            self.assertNotIn("official", self.rt.command(kind, None, self.rt.runs))

    def test_non_allowlisted_commands(self):
        with self.assertRaises(ValueError):
            self.rt.submit("smoke; whoami")
        with self.assertRaises(ValueError):
            self.rt.command("verify", (ROOT, "shell", "core"), self.rt.runs)

    @patch("dashboard.runtime.check_official")
    def test_duplicate_guard(self, _check):
        self.rt.op_lock.acquire()
        try:
            with self.assertRaisesRegex(ValueError,"in progress"):
                self.rt.submit("pilot")
        finally:
            self.rt.op_lock.release()

    def test_cancellation_guard_and_owned_request(self):
        with self.assertRaises(ValueError):
            self.rt.cancel("made-up")
        self.rt.active = dict(id="current", operation="pilot", cancel_requested=False)
        self.rt.process = Mock()
        self.rt.process.poll.return_value = None
        with self.assertRaises(ValueError):
            self.rt.cancel("different")
        self.rt.cancel("current")
        self.assertTrue(self.rt.cancel_path("current").is_file())
        self.assertTrue(self.rt.active["cancel_requested"])
        with self.assertRaises(ValueError):
            self.rt.cancel("current")

    def test_normalized_environment(self):
        with patch.dict("os.environ", {"COMPOSE_PROJECT_NAME":"other-project","CACHEPOL_DB_PORT":"55434",
                                       "DOCKER_HOST":"tcp://elsewhere:2375","PYTHONPATH":"other"}):
            actual = self.rt.env()
        self.assertEqual(actual["COMPOSE_PROJECT_NAME"], self.rt.project)
        self.assertEqual(actual["CACHEPOL_DB_PORT"], str(self.rt.db_port))
        self.assertNotIn("DOCKER_HOST", actual)
        self.assertIn(str(self.rt.core), actual["PYTHONPATH"])


class LocalProtocolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = DashboardServer(0, Runtime())
        cls.worker = threading.Thread(target=cls.server.serve_forever)
        cls.worker.start()
        cls.url = "http://" + cls.server.host

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def test_serves_real_pages_with_csp(self):
        with urlopen(self.url + "/") as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"Cache Pollution Lab", response.read())
            self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])

    def test_origin_and_host_guards(self):
        for headers in ({"Origin":"https://untrusted.invalid"},{"Host":"elsewhere"}):
            with self.subTest(headers=headers), self.assertRaises(HTTPError) as found:
                urlopen(Request(self.url + "/api/status", headers=headers))
            self.assertEqual(found.exception.code,403)

    def test_json_preserves_markup_as_data(self):
        value = {"label": '<script>&lt; "policy" >', "value": -0.031, "missing": None}
        handler = Mock()
        Handler.json(handler, value)
        payload = handler.wfile.write.call_args.args[0]
        self.assertEqual(json.loads(payload), value)
        self.assertNotIn(b"<", payload)
        self.assertNotIn(b">", payload)
        self.assertNotIn(b"&", payload)

    def test_rejects_unapproved_operations_and_bundles(self):
        with self.assertRaises(HTTPError) as found:
            urlopen(Request(self.url + "/api/job", b'{"operation":"reproduce"}', {"Content-Type":"application/json"}))
        self.assertEqual(found.exception.code,400)
        with self.assertRaises(HTTPError) as found:
            urlopen(self.url + "/api/evidence/download?id=unknown&file=../../.env")
        self.assertEqual(found.exception.code,400)


if __name__ == "__main__":
    unittest.main()
