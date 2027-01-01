# Component 01: Sources & Ingestion

[← Back to Main Repository](../../README.md)

## Purpose
Brings structured e-commerce data and return ticket records into Google Cloud BigQuery (`semantic-demo-519320`).

## Data Sources
| Source | Type | Location | Key Contents |
| :--- | :--- | :--- | :--- |
| **E-Commerce Core** | Structured (in-place) | `bigquery-public-data.thelook_ecommerce` | `users`, `orders`, `order_items`, `products` |
| **Return Tickets** | Unstructured / ticketed | `semantic_bronze.raw_return_tickets` | `ticket_id`, `order_id`, `product_id`, `return_date`, `status` |

## Verify in Cloud Shell
```bash
bq ls bigquery-public-data:thelook_ecommerce
bq ls semantic_bronze
