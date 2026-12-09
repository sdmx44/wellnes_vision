"""End-to-end tests for every WellnessVision REST endpoint."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient

import main
from src.services import analysis_service

API = "/api/v1"


class ApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.image_dir = os.path.join(cls.tmp.name, "raw")
        cls.out_dir = os.path.join(cls.tmp.name, "processed")
        cls.sample_paths = analysis_service.generate_samples(cls.image_dir, seed=2024)
        cls.client = TestClient(main.app)
        # Warm the model once so individual tests stay fast.
        cls.client.get(f"{API}/model/info")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        response = self.client.delete(f"{API}/session/")
        self.assertEqual(response.status_code, 200, response.text)

    # -- helpers ---------------------------------------------------------
    def analyze_path(self, path=None, **overrides):
        payload = {"path": path or self.sample_paths[0], "save": False}
        payload.update(overrides)
        response = self.client.post(f"{API}/analysis/image/path", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def upload(self, path=None, endpoint="/analysis/image/upload", data=None):
        path = path or self.sample_paths[0]
        with open(path, "rb") as handle:
            content = handle.read()
        response = self.client.post(
            f"{API}{endpoint}",
            files={"file": (os.path.basename(path), content, "image/png")},
            data=data or {"save": "false"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()


class SystemEndpointTests(ApiTestCase):
    def test_root_landing_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["service"], "WellnessVision API")
        self.assertIn("analysis", body["endpoints"])

    def test_health(self):
        response = self.client.get(f"{API}/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_config(self):
        response = self.client.get(f"{API}/config")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body["canny_presets"]), {"low", "medium", "high"})
        self.assertEqual(len(body["feature_names"]), 4)
        self.assertIn("disclaimer", body)

    def test_swagger_and_openapi(self):
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertEqual(self.client.get("/redoc").status_code, 200)
        schema = self.client.get("/openapi.json").json()
        self.assertIn(f"{API}/analysis/image/path", schema["paths"])
        self.assertIn(f"{API}/model/retrain", schema["paths"])

    def test_cors_preflight(self):
        response = self.client.options(
            f"{API}/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        self.assertIn(response.status_code, (200, 204))
        self.assertEqual(
            response.headers.get("access-control-allow-origin"),
            "http://localhost:3000",
        )


class AnalysisEndpointTests(ApiTestCase):
    def test_analyze_image_path(self):
        body = self.analyze_path(canny_preset="low", rotate=10)
        self.assertIn(body["result"]["label"], (0, 1))
        self.assertEqual(body["image"], os.path.basename(self.sample_paths[0]))
        self.assertEqual(body["processing"]["canny_pair"], [50, 150])
        self.assertEqual(body["processing"]["output_files"], [])
        self.assertTrue(0.0 <= body["result"]["probability"] <= 1.0)
        self.assertIn("metrics", body)
        self.assertIn("disclaimer", body)

    def test_analyze_image_upload(self):
        body = self.upload(data={"save": "false", "canny_preset": "medium"})
        self.assertEqual(body["processing"]["canny_pair"], [100, 200])
        self.assertEqual(body["dimensions"], [256, 256])
        self.assertTrue(body["tags"])

    def test_batch_folder_analysis(self):
        response = self.client.post(
            f"{API}/analysis/batch",
            json={"folder": self.image_dir, "out_dir": self.out_dir, "save": False},
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["total_images"], 12)
        self.assertEqual(body["analyzed"], 12)
        self.assertEqual(body["skipped"], [])
        self.assertEqual(body["accuracy"]["total"], 11)
        self.assertIsNotNone(body["batch_id"])
        self.assertEqual(len(body["records"]), 12)
        self.assertEqual(body["records"][0]["processing"]["output_files"], [])

    def test_batch_missing_folder_returns_404(self):
        response = self.client.post(
            f"{API}/analysis/batch",
            json={"folder": os.path.join(self.tmp.name, "does-not-exist")},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"], "not_found")

    def test_invalid_preset_returns_422(self):
        response = self.client.post(
            f"{API}/analysis/image/path",
            json={"path": self.sample_paths[0], "canny_preset": "extreme"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"], "validation_error")

    def test_missing_image_returns_404(self):
        response = self.client.post(
            f"{API}/analysis/image/path",
            json={"path": os.path.join(self.tmp.name, "nope.png")},
        )
        self.assertEqual(response.status_code, 404)

    def test_unsupported_extension_returns_422(self):
        response = self.client.post(
            f"{API}/analysis/image/path",
            json={"path": os.path.join(self.tmp.name, "notes.txt")},
        )
        self.assertEqual(response.status_code, 422)

    def test_empty_and_invalid_uploads(self):
        response = self.client.post(
            f"{API}/analysis/image/upload",
            files={"file": ("empty.png", b"", "image/png")},
            data={"save": "false"},
        )
        self.assertEqual(response.status_code, 400)

        response = self.client.post(
            f"{API}/analysis/image/upload",
            files={"file": ("bad.png", b"not an image", "image/png")},
            data={"save": "false"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"], "invalid_input")


class ModelEndpointTests(ApiTestCase):
    def test_model_info(self):
        response = self.client.get(f"{API}/model/info")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["parameters"], {"n_features": 4, "n_hidden": 8, "n_outputs": 1})
        self.assertTrue(body["model_loaded"])
        self.assertEqual(set(body["labels"]), {"0", "1"})

    def test_model_classify(self):
        response = self.client.post(
            f"{API}/model/classify",
            json={
                "foreground_ratio": 0.1,
                "edge_density": 0.01,
                "asymmetry": 0.01,
                "border_irregularity": 0.1,
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertIn(body["label"], (0, 1))
        self.assertTrue(set(body["tags"]) & {"clear-framing", "model-flagged"})

    def test_model_classify_quality_gate(self):
        response = self.client.post(
            f"{API}/model/classify",
            json={
                "foreground_ratio": 0.0,
                "edge_density": 0.0,
                "asymmetry": 0.0,
                "border_irregularity": 0.0,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["recapture"])
        self.assertEqual(body["tags"], ["needs-recapture"])

    def test_model_classify_validation(self):
        response = self.client.post(
            f"{API}/model/classify",
            json={
                "foreground_ratio": 3.0,
                "edge_density": 0.01,
                "asymmetry": 0.01,
                "border_irregularity": 0.1,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_model_retrain(self):
        response = self.client.post(
            f"{API}/model/retrain",
            json={"n_samples": 20, "epochs": 40, "seed": 1, "save": False},
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["n_train"], 16)
        self.assertEqual(body["n_val"], 4)
        self.assertEqual(len(body["losses"]), 40)
        self.assertFalse(body["saved"])
        self.assertTrue(body["model_path"].endswith("model_weights.npz"))


class SessionEndpointTests(ApiTestCase):
    def test_summary_records_and_lookup(self):
        first = self.analyze_path(self.sample_paths[0])
        second = self.analyze_path(self.sample_paths[1])

        summary = self.client.get(f"{API}/session/summary").json()
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["unique_images"], 2)

        listing = self.client.get(f"{API}/session/records").json()
        self.assertEqual(listing["total"], 2)
        self.assertEqual([record["id"] for record in listing["records"]],
                         [first["id"], second["id"]])

        one = self.client.get(f"{API}/session/records/{first['id']}")
        self.assertEqual(one.status_code, 200)
        self.assertEqual(one.json()["image"], first["image"])

        latest = self.client.get(f"{API}/session/records", params={"limit": 1}).json()
        self.assertEqual(latest["total"], 1)
        self.assertEqual(latest["records"][0]["id"], second["id"])

        missing = self.client.get(f"{API}/session/records/99999")
        self.assertEqual(missing.status_code, 404)

    def test_record_filters(self):
        first = self.analyze_path(self.sample_paths[0])
        second = self.analyze_path(self.sample_paths[3])
        records = [first, second]

        label1 = sum(record["result"]["label"] == 1 for record in records)
        response = self.client.get(f"{API}/session/records", params={"flagged": True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], label1)

        tag = first["tags"][0]
        expected = [record for record in records if tag in record["tags"]]
        tagged = self.client.get(f"{API}/session/records", params={"tag": tag}).json()
        self.assertEqual(tagged["total"], len(expected))
        self.assertTrue(all(tag in record["tags"] for record in tagged["records"]))

        tagged_ids = {record["id"] for record in tagged["records"]}
        self.assertIn(first["id"], tagged_ids)

        non_recapture = self.client.get(
            f"{API}/session/records", params={"recapture": False}).json()
        self.assertEqual(non_recapture["total"], 2)

    def test_tags_images_and_empty_batches(self):
        record = self.analyze_path(self.sample_paths[0])

        tags = self.client.get(f"{API}/session/tags").json()
        self.assertEqual(tags["tags"], record["tags"])
        self.assertEqual(tags["count"], len(record["tags"]))

        images = self.client.get(f"{API}/session/images").json()
        self.assertEqual(images["images"], [record["image"]])

        batches = self.client.get(f"{API}/session/batches").json()
        self.assertEqual(batches["count"], 0)

    def test_batches_list_after_folder_run(self):
        response = self.client.post(
            f"{API}/analysis/batch",
            json={"folder": self.image_dir, "out_dir": self.out_dir, "save": False},
        )
        self.assertEqual(response.status_code, 200)
        batch_id = response.json()["batch_id"]

        batches = self.client.get(f"{API}/session/batches").json()
        self.assertEqual(batches["count"], 1)
        self.assertEqual(batches["batches"][0]["batch_id"], batch_id)
        self.assertEqual(len(batches["batches"][0]["record_ids"]), 12)

    def test_exports_charts_and_downloads(self):
        self.analyze_path(self.sample_paths[0])
        json_path = os.path.join(self.out_dir, "session.json")
        csv_path = os.path.join(self.out_dir, "session.csv")

        response = self.client.post(f"{API}/session/export/json",
                                    json={"path": json_path})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["record_count"], 1)
        with open(json_path, encoding="utf-8") as handle:
            exported = json.load(handle)
        self.assertEqual(len(exported["records"]), 1)

        response = self.client.post(f"{API}/session/export/csv",
                                    json={"path": csv_path})
        self.assertEqual(response.status_code, 200)
        self.assertGreater(os.path.getsize(csv_path), 0)

        response = self.client.post(f"{API}/session/charts",
                                    json={"out_dir": self.out_dir})
        self.assertEqual(response.status_code, 200)
        for path in response.json()["paths"]:
            self.assertTrue(os.path.isfile(path))

        download = self.client.get(f"{API}/session/export/json")
        self.assertEqual(download.status_code, 200)
        self.assertIn("records", download.json())

        download = self.client.get(f"{API}/session/export/csv")
        self.assertEqual(download.status_code, 200)
        self.assertIn("image", download.text)

    def test_reset_session(self):
        self.analyze_path(self.sample_paths[0])
        response = self.client.delete(f"{API}/session/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("started_at", response.json())
        summary = self.client.get(f"{API}/session/summary").json()
        self.assertEqual(summary["total"], 0)


class SampleEndpointTests(ApiTestCase):
    def test_generate_and_list_samples(self):
        target = os.path.join(self.tmp.name, "generated")
        response = self.client.post(
            f"{API}/samples/generate", json={"out_dir": target, "seed": 7})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["count"], 12)
        self.assertEqual(len(body["paths"]), 12)
        self.assertTrue(all(os.path.isfile(path) for path in body["paths"]))

        listing = self.client.get(f"{API}/samples/images",
                                  params={"folder": target})
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["count"], 12)

        missing = self.client.get(
            f"{API}/samples/images",
            params={"folder": os.path.join(self.tmp.name, "missing")},
        )
        self.assertEqual(missing.status_code, 404)

    def test_list_default_folder(self):
        response = self.client.get(f"{API}/samples/images")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["count"], 1)


if __name__ == "__main__":
    unittest.main()
