# Conditions

Jexflow supports conditions in two different places. They answer different
questions:

- Step-level `conditions` filter extracted results **after** a request runs.
- `for_each.when` decides whether a request should run **for each loop item**.

Use `for_each.when` when an item should remain in the final results but does not
need an additional request.

## Condition syntax

A condition compares a field with a value:

```json
{
  "field": "category",
  "operator": "equals",
  "value": "fruit"
}
```

`field` supports dot-separated paths such as `product.category`. The comparison
value can be a string, number, boolean, or a template such as `"{{wanted_category}}"`.
When `field` is omitted, the whole item is compared.

Supported operators:

| Operator | Meaning |
| --- | --- |
| `contains` | The field contains the given text or list value. Text comparison is case-insensitive. |
| `not_contains` | The field does not contain the given value. |
| `equals` | The field equals the given value. Text comparison is case-insensitive; numeric strings can match numbers. |
| `not_equals` | The field does not equal the given value. |
| `bigger_than` | The field is greater than the given value. |
| `smaller_than` | The field is less than the given value. |

## Combine conditions with `any` and `all`

Use `any` when at least one condition must match:

```json
{
  "any": [
    {
      "field": "category",
      "operator": "equals",
      "value": "fruit"
    },
    {
      "field": "category",
      "operator": "equals",
      "value": "vegetable"
    }
  ]
}
```

Use `all` when every condition must match:

```json
{
  "all": [
    {
      "field": "category",
      "operator": "equals",
      "value": "fruit"
    },
    {
      "field": "price",
      "operator": "smaller_than",
      "value": 5
    }
  ]
}
```

Groups can contain individual conditions or other `any`/`all` groups.

## Conditional `for_each` request

The following workflow gets all products from a store, then fetches extra
information only for fruit and vegetables:

```json
{
  "name": "store_products",
  "variables": {
    "base_url": "https://example.com"
  },
  "steps": [
    {
      "id": "products",
      "request": {
        "url": "{{base_url}}/products"
      },
      "extract": {
        "selector": "$[*]",
        "selector_type": "jsonpath"
      }
    },
    {
      "id": "product_details",
      "for_each": {
        "from": "products",
        "when": {
          "any": [
            {
              "field": "category",
              "operator": "equals",
              "value": "fruit"
            },
            {
              "field": "category",
              "operator": "equals",
              "value": "vegetable"
            }
          ]
        }
      },
      "request": {
        "url": "{{base_url}}/products/{{id}}/details"
      },
      "fields": {
        "origin": {
          "extract": {
            "selector": "$.origin",
            "selector_type": "jsonpath"
          }
        }
      }
    }
  ]
}
```

The condition is evaluated for each item selected by `for_each`. If `field` is
also set in `for_each`, it is evaluated for each selected sub-item, with the
parent item's fields available as well.

When `when` does not match:

- Jexflow makes no request for that iteration.
- The source item is passed through unchanged.
- The iteration trace marks the request as skipped.

When `when` matches, the request runs and extracted fields are merged with the
source item. If the response yields no extracted items, the source item is still
kept. If extraction yields multiple items, the existing `for_each` behavior is
preserved: the source item is merged into each extracted result.

## Filter extracted results with step-level `conditions`

Step-level `conditions` remain useful when the goal is to remove extracted
results that do not match. They run after the step's request and extraction:

```json
{
  "id": "available_products",
  "request": {
    "url": "https://example.com/products"
  },
  "extract": {
    "selector": "$[*]",
    "selector_type": "jsonpath"
  },
  "conditions": [
    {
      "field": "in_stock",
      "operator": "equals",
      "value": true
    }
  ]
}
```

Unlike `for_each.when`, step-level `conditions` remove non-matching results;
they do not prevent the request from being made and do not pass rejected items
through.
