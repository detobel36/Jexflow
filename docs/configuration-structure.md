# Configuration Structure

> HTML extraction uses XPath; CSS selector types are rejected. See
> [XPATH.md](../XPATH.md) for details.

## Top-Level JSON Schema

Every scraper configuration is represented as a JSON object containing global metadata, global variables, and an ordered array of workflow `steps`.

### Configuration Architecture Diagram

```mermaid
classDiagram
    class ScraperConfig {
        +String name
        +String version
        +Object variables
        +List~Step~ steps
    }
    class Step {
        +String id
        +String parser
        +ForEach for_each
        +Request request
        +Extract extract
        +Map~String, Field~ fields
        +List~Condition~ conditions
    }
    class ForEach {
        +String from
        +String field
        +String sub_field
        +Condition when
    }
    class Condition {
        +String field
        +String operator
        +Any value
        +List~Condition~ any
        +List~Condition~ all
    }
    class Request {
        +String method
        +String url
        +String response_type
        +Map headers
        +Map params
    }
    class Extract {
        +String selector
        +String selector_type
    }
    class Field {
        +Extract extract
        +String type
        +String attribute
        +List transform
        +Map~String, Field~ fields
    }

    ScraperConfig "1" *-- "*" Step
    Step "0..1" *-- "1" ForEach
    Step "0..1" *-- "1" Request
    Step "0..1" *-- "1" Extract
    Step "0..1" *-- "*" Field
    Step "0..*" *-- "1" Condition
    ForEach "0..1" *-- "1" Condition
    Field "0..1" *-- "1" Extract
    Field "0..1" *-- "*" Field
```

### Schema Overview

| Key | Type | Required | Description |
| --- | --- | --- | --- |
| `name` | string | **Yes** | A unique name or identifier for the scraper configuration. |
| `version` | string | No | Optional version string (e.g. `"1.0"`). |
| `variables` | object | No | Global key-value template variables. |
| `steps` | array | **Yes** | Sequential execution steps. See [Workflows & Loops](workflows-and-loops.md). |

---

## JSON Schema & Validation

All Jexflow configurations strictly adhere to a **JSON Schema Draft-07** definition located at [`jexflow/config/validator.py`](../jexflow/config/validator.py) as `SCRAPER_CONFIG_SCHEMA`.

### Programmatic Validation

Configuration loading and validation are handled by `ConfigValidator` and `ConfigLoader`:

```python
from jexflow.config import ConfigLoader, ConfigValidator

# Validate raw configuration dictionary
ConfigValidator.validate(config_dict)

# Or load directly from JSON string or file with built-in schema validation
config = ConfigLoader.load_from_json(json_str)
config = ConfigLoader.load_from_file("path/to/config.json")
```

If validation fails, a `ConfigValidationError` is raised detailing all mismatched properties and line paths.

### Key Schema Constraints

1. **Strict Extractions**: Field extraction definitions require selector properties (`selector`, `selector_type`) to be nested inside an `extract` object for both leaf and nested fields.
2. **Condition Operators**: Conditions use snake_case operators (`contains`, `not_contains`, `equals`, `not_equals`, `bigger_than`, `smaller_than`) and can be combined with `any` or `all`.
3. **Conditional Loops**: `for_each.when` controls whether a request runs for each loop item. See [Conditions](conditions.md).
4. **Selector Types**: Supported selector types are `"xpath"`, `"jsonpath"`, and `"json"`. Use XPath for HTML.

---

## Complete JSON Configuration Example

```json
{
  "name": "e_commerce_catalog_scraper",
  "version": "1.0",
  "variables": {
    "base_url": "https://example.com",
    "user_agent": "Jexflow-Scraper/1.0"
  },
  "steps": [
    {
      "id": "category_products",
      "request": {
        "method": "GET",
        "url": "{{base_url}}/category/books",
        "headers": {
          "User-Agent": "{{user_agent}}"
        }
      },
      "extract": {
        "selector": ".//*[contains(concat(' ', normalize-space(@class), ' '), ' product-card ')]",
        "selector_type": "xpath"
      },
      "fields": {
        "product_id": {
          "extract": {
            "selector": ".//*[self::a and contains(concat(' ', normalize-space(@class), ' '), ' product-link ')]",
            "selector_type": "xpath"
          },
          "attribute": "data-id",
          "type": "attribute"
        },
        "title": {
          "extract": {
            "selector": ".//h3[contains(concat(' ', normalize-space(@class), ' '), ' title ')]",
            "selector_type": "xpath"
          },
          "type": "text",
          "transform": ["trim"]
        }
      }
    }
  ]
}
```

---

## Steps Structure

Each step defines a stage in the scraping workflow.

### Step Properties

| Key | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | string | **Yes** | Step identifier. Output is stored under `id` for subsequent steps. |
| `parser` | string | No | Optional parser type override (`"html"`, `"json"`, etc.). Auto-detected if omitted. |
| `request` | object | No | HTTP request parameters (`url`, `method`, `response_type`, `headers`, `params`). See [HTTP Requests](requests.md). |
| `extract` | object | No | Root element selector for container items. See [Extraction & Selectors](extraction-and-selectors.md). |
| `fields` | object | No | Extraction rules for individual or nested fields. See [Extraction & Selectors](extraction-and-selectors.md). |
| `for_each` | object | No | Iterates over previous step results or sub-items. See [Workflows & Loops](workflows-and-loops.md). |
| `include` | string | No | Instead of a normal step, includes another JSON flow at this position. The path is relative to the file containing the include. |
| `conditions` | array | No | Filters extracted results after this step has run. This does not skip requests in a `for_each` loop. See [Conditions](conditions.md). |

### Including another flow

An include is written as an item in `steps` and contains only the `include` property:

```json
{
  "name": "main",
  "variables": {
    "base_url": "https://example.com",
    "language": "en"
  },
  "steps": [
    { "id": "start", "request": { "url": "{{base_url}}" } },
    { "include": "flows/details.json" },
    { "id": "finish", "request": { "url": "{{base_url}}/done" } }
  ]
}
```

The included file is a regular Jexflow configuration. Its steps are inserted at the include position, and nested includes are resolved relative to their own files. Variables are merged globally: variables declared by an included flow override variables with the same name from its parent, while all other parent variables remain available. When multiple flows define the same variable, the later include in step order takes precedence.

Circular includes, missing files, and duplicate step IDs in the expanded flow are rejected with a configuration error. Include paths in configurations loaded from a Python dictionary or JSON string are relative to the current working directory by default; `ConfigLoader.load_from_dict` and `ConfigLoader.load_from_json` accept `base_dir` to choose another base directory.

---

## Feature Deep Dives

To learn more about specific configuration sections:

1. **[HTTP Requests](requests.md)** - Detailed guide on methods (`GET`, `POST`, `PUT`), `response_type` (`"html"`, `"json"`), headers, URL params, and dynamic templating.
2. **[Extraction and Selectors](extraction-and-selectors.md)** - Container extraction vs field extraction, XPath for HTML, JSONPath for JSON, and HTML attributes.
3. **[Transformations Pipeline](transformations.md)** - Transforming extracted text values with built-in or custom transformers.
4. **[Workflows & Loops](workflows-and-loops.md)** - Building multi-step scrapers and running `for_each` loops across results.

---

**Next:** Learn how to configure [HTTP Requests](requests.md).
