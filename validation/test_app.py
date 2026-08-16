import json
import os
import sys
import threading
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "application"
sys.path.insert(0, str(APP_DIR))

from app import create_server
from product_catalog import ProductCatalog
from product_repository import InMemoryProductRepository, ProductRecord

contract = json.loads((ROOT / "product_contracts_seed" / "mathematics_AI_program.json").read_text(encoding="utf-8"))
catalog = ProductCatalog(InMemoryProductRepository([
    ProductRecord("mathematics_ai_program", "Mathematics AI Program", "1.0", "math.json", contract)
]))
server = create_server("127.0.0.1", 0, product_catalog=catalog)
thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
BASE = f"http://127.0.0.1:{server.server_port}"

def run():
    with urlopen(BASE + "/health", timeout=5) as r:
        data = json.loads(r.read()); assert r.status == 200 and data["product"] == "Kokopelli Engine"
    with urlopen(BASE + "/", timeout=5) as r:
        body = r.read(); assert b"Kokopelli Engine" in body
        assert r.headers.get("X-Content-Type-Options") == "nosniff"
    with urlopen(BASE + "/api/products", timeout=5) as r:
        data = json.loads(r.read()); assert data["products"][0]["product_id"] == "mathematics_ai_program"
    print("3 application validation tests passed")

if __name__ == "__main__":
    try: run()
    finally: server.shutdown(); server.server_close()
