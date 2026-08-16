# Kokopelli Engine V1 — Deployment Notes

## Deployment boundary

Deploy the `application/` directory to Cloud Run. Product behavioral contracts are **not** packaged into the Cloud Run application directory.

## Required configuration

- `GOOGLE_CLOUD_PROJECT`
- `VERTEX_LOCATION` (default: `us-central1`)
- `VERTEX_MODEL` (default: `gemini-2.5-flash`)
- `KOKOPELLI_PRODUCT_BUCKET`
- `KOKOPELLI_PRODUCT_PREFIX` (optional; recommended: `kokopelli-products`)

## Behavioral-contract repository

Create a Google Cloud Storage bucket separately from the Cloud Run application lifecycle. Upload approved product JSON files from `product_contracts_seed/` or later approved product-contract sources.

The Cloud Run service identity needs only the permissions required to list/read the configured product objects. Product publishing/updating should use a separate authorized identity/process.

## Deployment sequence

1. Build/deploy the Cloud Run application from `application/`.
2. Create/configure the Google Cloud Storage product repository.
3. Upload the current approved Mathematics JSON contract.
4. Configure `KOKOPELLI_PRODUCT_BUCKET` and optional prefix on Cloud Run.
5. Grant the Cloud Run service identity read/list access to the product repository.
6. Validate `/health`, `/api/products`, Mathematics execution, then a second product.
