"""
Web Server for the Intelligent Courier Planning System.

Pure Python standard-library HTTP server serving the interactive web UI
and exposing live JSON API endpoints backed by the Python algorithms.
"""

from __future__ import annotations

import argparse
import io
import json
import mimetypes
import os
import unittest
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List
from urllib.parse import parse_qs, urlparse

from courier_planner import (
    CityGraph,
    DeliveryPoint,
    Parcel,
    RoadEdge,
    generate_synthetic_dataset,
    get_preset_dataset,
    list_presets,
    run_courier_plan,
    run_scaling_benchmark,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


def _graph_from_payload(graph_data: Dict) -> CityGraph:
    """Reconstruct a CityGraph object from JSON payload."""
    graph = CityGraph()
    for pt in graph_data.get("points", []):
        graph.add_point(
            DeliveryPoint(
                node_id=str(pt["node_id"]),
                label=str(pt.get("label", pt["node_id"])),
                x=float(pt.get("x", 100.0)),
                y=float(pt.get("y", 100.0)),
                is_depot=bool(pt.get("is_depot", False)),
            )
        )
    for edge in graph_data.get("edges", []):
        graph.add_edge(
            RoadEdge(
                source=str(edge["source"]),
                target=str(edge["target"]),
                distance=float(edge["distance"]),
                bidirectional=bool(edge.get("bidirectional", True)),
            )
        )
    return graph


def _parcels_from_payload(parcel_list: List[Dict]) -> List[Parcel]:
    """Reconstruct Parcel objects from JSON payload."""
    parcels: List[Parcel] = []
    for item in parcel_list:
        parcels.append(
            Parcel(
                parcel_id=str(item["parcel_id"]),
                destination=str(item["destination"]),
                weight=int(item["weight"]),
                value=int(item["value"]),
                deadline=int(item["deadline"]),
                priority=int(item.get("priority", 3)),
                description=str(item.get("description", "")),
            )
        )
    return parcels


def _run_unittest_suite() -> Dict:
    """Execute the Python unittest suite and return structured test telemetry."""
    loader = unittest.TestLoader()
    suite = loader.discover(str(BASE_DIR / "tests"))
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2)
    result = runner.run(suite)

    return {
        "was_successful": result.wasSuccessful(),
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "output": stream.getvalue(),
    }


class CourierRequestHandler(BaseHTTPRequestHandler):
    """Handles static file serving and JSON API endpoints."""

    def log_message(self, format: str, *args) -> None:
        # Keep console output concise.
        print(f"[HTTP] {self.address_string()} - {format % args}")

    def _send_json(self, payload: Dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/presets":
            presets = list_presets()
            preset_id = parse_qs(parsed.query).get("id", ["classroom_demo"])[0]
            graph, parcels, cap, label = get_preset_dataset(preset_id)
            plan = run_courier_plan(graph, parcels, cap, sort_criteria="deadline")
            self._send_json(
                {
                    "presets": presets,
                    "active_preset": preset_id,
                    "dataset_label": label,
                    "plan": plan,
                }
            )
            return

        if path == "/api/health":
            self._send_json({"status": "ok"})
            return

        # Serve static frontend files.
        rel_path = "index.html" if path == "/" else path.lstrip("/")
        file_path = (STATIC_DIR / rel_path).resolve()

        # Prevent directory traversal outside static/.
        if not str(file_path).startswith(str(STATIC_DIR.resolve())) or not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        mime_type, _ = mimetypes.guess_type(str(file_path))
        content = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()

            if path == "/api/plan":
                if "graph" in body and "parcels" in body:
                    graph = _graph_from_payload(body["graph"])
                    parcels = _parcels_from_payload(body["parcels"])
                    capacity = int(body.get("capacity", 15))
                    dataset_label = str(body.get("dataset_label", "Custom Dataset"))
                else:
                    preset_id = str(body.get("preset_id", "classroom_demo"))
                    graph, parcels, default_cap, dataset_label = get_preset_dataset(preset_id)
                    capacity = int(body.get("capacity", default_cap))

                sort_criteria = str(body.get("sort_criteria", "deadline"))
                include_table = bool(body.get("include_dp_table", True))
                plan = run_courier_plan(
                    graph=graph,
                    parcels=parcels,
                    capacity=capacity,
                    sort_criteria=sort_criteria,
                    include_dp_table=include_table,
                )
                self._send_json({"dataset_label": dataset_label, "plan": plan})
                return

            if path == "/api/generate":
                num_parcels = max(1, min(100, int(body.get("num_parcels", 16))))
                num_nodes = max(4, min(24, int(body.get("num_nodes", 10))))
                capacity = max(1, min(200, int(body.get("capacity", 28))))
                seed = int(body.get("seed", 7))
                sort_criteria = str(body.get("sort_criteria", "deadline"))

                graph, parcels, cap, label = generate_synthetic_dataset(
                    num_parcels=num_parcels,
                    num_nodes=num_nodes,
                    capacity=capacity,
                    seed=seed,
                )
                plan = run_courier_plan(graph, parcels, cap, sort_criteria=sort_criteria)
                self._send_json({"dataset_label": label, "plan": plan})
                return

            if path == "/api/benchmark":
                sizes = body.get("sizes", [10, 25, 50, 100, 200, 350])
                clean_sizes = [max(5, min(600, int(s))) for s in sizes[:10]]
                seed = int(body.get("seed", 101))
                result = run_scaling_benchmark(sizes=clean_sizes, seed=seed)
                self._send_json(result)
                return

            if path == "/api/tests":
                test_report = _run_unittest_suite()
                self._send_json(test_report)
                return

            self._send_json({"error": f"Unknown endpoint: {path}"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)


def main() -> None:
    parser = argparse.ArgumentParser(description="Intelligent Courier Planning Web Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")), help="Port number")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), CourierRequestHandler)
    print(f"Intelligent Courier Planning System running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    main()
