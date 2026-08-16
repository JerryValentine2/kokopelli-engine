from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from mercury_runtime import RuntimeErrorPublic


@dataclass(frozen=True)
class ProductRecord:
    product_id: str
    product_name: str
    version: str
    object_name: str
    contract: dict[str, Any]

    def public_metadata(self) -> dict[str, str]:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "version": self.version,
        }


class GCSProductRepository:
    """Read-only Kokopelli product repository backed by Google Cloud Storage."""

    def __init__(self, bucket_name: str | None = None, prefix: str | None = None):
        self.bucket_name = bucket_name or os.getenv("KOKOPELLI_PRODUCT_BUCKET")
        self.prefix = (prefix if prefix is not None else os.getenv("KOKOPELLI_PRODUCT_PREFIX", "")).strip("/")
        self._client = None
        if not self.bucket_name:
            raise RuntimeErrorPublic(
                "KOKOPELLI_PRODUCT_BUCKET is not configured on the server.",
                "PRODUCT_REPOSITORY_NOT_CONFIGURED",
                503,
            )

    def _get_client(self):
        if self._client is not None:
            return self._client
        try:
            from google.cloud import storage
        except ImportError as exc:
            raise RuntimeErrorPublic(
                "The Google Cloud Storage client library is not installed.",
                "PLATFORM_DEPENDENCY_MISSING",
                503,
            ) from exc
        try:
            self._client = storage.Client()
        except Exception as exc:
            raise RuntimeErrorPublic(
                "Google Cloud Storage could not be initialized.",
                "PRODUCT_REPOSITORY_UNAVAILABLE",
                503,
            ) from exc
        return self._client

    def list_products(self) -> list[ProductRecord]:
        try:
            client = self._get_client()
            prefix = f"{self.prefix}/" if self.prefix else None
            blobs = client.list_blobs(self.bucket_name, prefix=prefix)
            records: list[ProductRecord] = []
            seen_ids: set[str] = set()
            for blob in blobs:
                if not blob.name.lower().endswith(".json"):
                    continue
                try:
                    contract = json.loads(blob.download_as_text(encoding="utf-8"))
                    record = self._record_from_contract(blob.name, contract)
                except (json.JSONDecodeError, UnicodeDecodeError, ValueError, TypeError):
                    continue
                if record.product_id in seen_ids:
                    raise RuntimeErrorPublic(
                        f"Duplicate Kokopelli product_id detected: {record.product_id}",
                        "DUPLICATE_PRODUCT_ID",
                        503,
                    )
                seen_ids.add(record.product_id)
                records.append(record)
            return sorted(records, key=lambda r: (r.product_name.lower(), r.product_id))
        except RuntimeErrorPublic:
            raise
        except Exception as exc:
            raise RuntimeErrorPublic(
                "The Kokopelli product repository could not be read.",
                "PRODUCT_REPOSITORY_UNAVAILABLE",
                503,
            ) from exc

    @staticmethod
    def _record_from_contract(object_name: str, contract: Any) -> ProductRecord:
        if not isinstance(contract, dict):
            raise ValueError("Contract must be a JSON object")

        # Preferred V1 metadata shape.
        product = contract.get("product") if isinstance(contract.get("product"), dict) else {}
        product_id = product.get("product_id") or product.get("id")
        product_name = product.get("product_name") or product.get("name")
        version = product.get("version")

        # Backward-compatible read of the existing approved Mathematics contract.
        metadata = contract.get("metadata") if isinstance(contract.get("metadata"), dict) else {}
        header = contract.get("contract") if isinstance(contract.get("contract"), dict) else {}
        product_id = product_id or metadata.get("product_id") or metadata.get("program_id")
        product_name = product_name or metadata.get("product_name") or metadata.get("program_name") or header.get("name")
        version = version or metadata.get("version") or header.get("version")

        if not all(isinstance(v, str) and v.strip() for v in (product_id, product_name, version)):
            raise ValueError("Missing product identity metadata")

        return ProductRecord(
            product_id=product_id.strip(),
            product_name=product_name.strip(),
            version=version.strip(),
            object_name=object_name,
            contract=contract,
        )


class InMemoryProductRepository:
    """Test fixture repository; never used by the deployed application."""

    def __init__(self, products: list[ProductRecord]):
        self.products = products

    def list_products(self) -> list[ProductRecord]:
        return list(self.products)
