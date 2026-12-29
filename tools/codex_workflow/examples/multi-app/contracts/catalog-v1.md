# Catalog v1

GET /v1/items/SKU-A returns 200 with {"sku":"SKU-A","stock":5}. PATCH on the same path
accepts {"stock":2} for an operator. A customer receives 403 and no state change. Stock
is a nonnegative integer. Unknown SKU returns 404. Every client tolerates added fields.
