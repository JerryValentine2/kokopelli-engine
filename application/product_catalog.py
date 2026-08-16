from __future__ import annotations

from product_repository import ProductRecord
from mercury_runtime import RuntimeErrorPublic


class ProductCatalog:
    def __init__(self, repository):
        self.repository = repository

    def records(self) -> list[ProductRecord]:
        return self.repository.list_products()

    def public_products(self) -> list[dict[str, str]]:
        return [record.public_metadata() for record in self.records()]

    def resolve(self, product_id: str) -> ProductRecord:
        if not isinstance(product_id, str) or not product_id.strip():
            raise RuntimeErrorPublic("Select a valid product.", "PRODUCT_REQUIRED", 400)
        matches = [r for r in self.records() if r.product_id == product_id.strip()]
        if not matches:
            raise RuntimeErrorPublic("The selected product is not available.", "PRODUCT_NOT_FOUND", 404)
        if len(matches) != 1:
            raise RuntimeErrorPublic("The selected product is ambiguous.", "DUPLICATE_PRODUCT_ID", 503)
        return matches[0]
