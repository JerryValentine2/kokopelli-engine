import json
import os
import sys
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "application"
sys.path.insert(0, str(APP_DIR))

os.environ["GOOGLE_CLOUD_PROJECT"] = "test-project"
os.environ["VERTEX_LOCATION"] = "us-central1"
os.environ["VERTEX_MODEL"] = "test-model"

import app
from mercury_runtime import RuntimeErrorPublic
from product_catalog import ProductCatalog
from product_repository import GCSProductRepository, InMemoryProductRepository, ProductRecord

math_contract = json.loads((ROOT / "product_contracts_seed" / "mathematics_AI_program.json").read_text(encoding="utf-8"))
other_contract = {
    "product": {"product_id": "conversation", "product_name": "Conversation Practice", "version": "1.0"},
    "output_contract": {"response_format": {"fields": {"session_status": {"nullable": False}, "learner_message": {"nullable": False}}}}
}
records = [
    ProductRecord("mathematics_ai_program", "Mathematics AI Program", "1.0", "mathematics_AI_program.json", math_contract),
    ProductRecord("conversation", "Conversation Practice", "1.0", "conversation.json", other_contract),
]
catalog = ProductCatalog(InMemoryProductRepository(records))

class FakeRuntime:
    def __init__(self, contract): self.contract = contract
    def respond(self, payload):
        name = self.contract.get("product", {}).get("product_name") or self.contract.get("metadata", {}).get("program_name")
        return {"session_status": "active", "learning_objective": "Test objective", "learner_message": f"Running {name}"}

app.create_runtime = lambda contract: FakeRuntime(contract)
server = app.create_server("127.0.0.1", 0, product_catalog=catalog)
thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
BASE = f"http://127.0.0.1:{server.server_port}"

def get(path):
    try:
        with urlopen(BASE + path, timeout=5) as r: return r.status, json.loads(r.read()) if path.startswith('/api/') or path == '/health' else r.read()
    except HTTPError as e: return e.code, json.loads(e.read())

def post(payload):
    req = Request(BASE + "/api/session", data=json.dumps(payload).encode(), method="POST", headers={"Content-Type":"application/json"})
    try:
        with urlopen(req, timeout=5) as r: return r.status, json.loads(r.read())
    except HTTPError as e: return e.code, json.loads(e.read())

def run():
    status, health = get('/health'); assert status == 200 and health['product'] == 'Kokopelli Engine'
    status, products = get('/api/products'); assert status == 200 and len(products['products']) == 2
    ids = {p['product_id'] for p in products['products']}; assert ids == {'mathematics_ai_program','conversation'}
    status, data = post({"product_id":"conversation","session_status":"new","prompt":"Practice small talk","history":[]})
    assert status == 200 and data['product_id'] == 'conversation' and 'Conversation Practice' in data['learner_message']
    status, data = post({"product_id":"mathematics_ai_program","session_status":"new","prompt":"Fractions","history":[]})
    assert status == 200 and data['product_id'] == 'mathematics_ai_program' and 'Mathematics AI Program' in data['learner_message']
    status, data = post({"product_id":"missing","session_status":"new","prompt":"Hi","history":[]})
    assert status == 404 and data['code'] == 'PRODUCT_NOT_FOUND'

    legacy = GCSProductRepository._record_from_contract('math.json', math_contract)
    assert legacy.product_id == 'mathematics_ai_program'
    modern = GCSProductRepository._record_from_contract('conversation.json', other_contract)
    assert modern.product_id == 'conversation'
    try:
        GCSProductRepository._record_from_contract('bad.json', {"hello":"world"})
        raise AssertionError('Invalid product should fail validation')
    except ValueError:
        pass
    print('8 product-engine validation tests passed')

if __name__ == '__main__':
    try: run()
    finally: server.shutdown(); server.server_close()
