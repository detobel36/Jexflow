# Using Jexflow as a Python Library

> HTML selection uses XPath only; CSS selector support is not available. See
> [XPATH.md](../XPATH.md).

Jexflow is not only a CLI tool for running configuration-driven scraping workflows; it can also be used directly as a Python library, similar to libraries like **BeautifulSoup** or **PyQuery**.

Whether you want to perform quick DOM/JSON queries programmatically, build custom scraping scripts, or extend Jexflow's document parsing capabilities, Jexflow provides both low-level and high-level Python APIs.

---

## 1. High-Level Usage: Running Scrapers Programmatically (`Scraper`)

The `Scraper` class is the primary entry point for executing full Jexflow workflows in Python.

### Loading from File, Dict, or JSON String

```python
from jexflow import Scraper

# 1. From a JSON file path
scraper = Scraper("workflow.json")
results = scraper.run()

# 2. From a dictionary
config_dict = {
    "name": "Quick Search",
    "version": "1.0",
    "steps": [
        {
            "id": "fetch_page",
            "request": {"method": "GET", "url": "https://example.com"},
            "extract": {
                "selector": ".//div[contains(concat(' ', normalize-space(@class), ' '), ' article ')]",
                "selector_type": "xpath"
            },
            "fields": {
                "title": {
                    "extract": {"selector": ".//h2", "selector_type": "xpath"},
                    "type": "text"
                }
            }
        }
    ]
}
scraper = Scraper(config_dict)
results = scraper.run()

# 3. From a raw JSON string
raw_json = '{"name": "test", "version": "1.0", "steps": []}'
scraper = Scraper(raw_json)
results = scraper.run()
```

---

## 2. Low-Level Usage: Parsing and XPath Selection

For quick HTML or JSON parsing without defining full multi-step workflows,
Jexflow offers document wrappers (`HTMLDocument`, `JSONDocument`) and selector
engines (`XPathSelectorEngine`, `JSONPathSelectorEngine`).

### HTML Parsing and XPath Queries

```python
from jexflow.parser import HTMLDocument, XPathSelectorEngine
from jexflow.extraction import ElementExtractor

html_content = '<div class="product"><h1 class="title">Laptop</h1><a href="/buy" class="link">Buy Now</a></div>'

# Parse document
doc = HTMLDocument(html_content)

# Extract field values directly using ElementExtractor
titles = ElementExtractor.extract_field_values(
    doc,
    ".//h1[contains(concat(' ', normalize-space(@class), ' '), ' title ')]",
    selector_type="xpath",
    extraction_type="text",
)
print(titles)  # ['Laptop']

# XPath can select attribute values directly
links = ElementExtractor.extract_field_values(
    doc, ".//a/@href", selector_type="xpath"
)
print(links)   # ['/buy']

# Or use the XPath engine directly
xpath_engine = XPathSelectorEngine()
nodes = xpath_engine.select(doc, ".//h1")
print("".join(nodes[0].itertext()))  # Laptop
```

### JSON Parsing & Querying with JSONPath

Jexflow standardizes HTML and JSON extraction with unified selector models.

```python
from jexflow.parser import JSONDocument, JSONPathSelectorEngine
from jexflow.extraction import ElementExtractor

json_data = '{"store": {"books": [{"title": "Book A", "price": 10}, {"title": "Book B", "price": 15}]}}'

doc = JSONDocument(json_data)

# Extract titles using JSONPath
titles = ElementExtractor.extract_field_values(doc, "$.store.books[*].title", selector_type="jsonpath")
print(titles)  # ['Book A', 'Book B']

# Query nodes directly using JSONPathSelectorEngine
jsonpath_engine = JSONPathSelectorEngine()
book_prices = jsonpath_engine.select(doc, "$.store.books[*].price")
print(book_prices)  # [10, 15]
```

---

## 3. Extending Document Parsers & Selector Engines

Jexflow is extensible. You can register custom document parsers or selector engines at runtime using `register_document_parser` and `register_selector_engine`.

### Registering a Custom Document Parser

```python
from jexflow.parser import BaseDocument, register_document_parser, get_document

class CustomXMLDocument(BaseDocument):
    def __init__(self, content: str):
        self._content = content

    @property
    def raw_content(self):
        return self._content

# Register custom parser factory
register_document_parser("xml", CustomXMLDocument)

# Retrieve document using registered type
doc = get_document("<xml><item>Data</item></xml>", parser_type="xml")
print(isinstance(doc, CustomXMLDocument))  # True
```

### Registering a Custom Selector Engine

```python
from jexflow.parser import SelectorEngine, register_selector_engine, get_selector_engine

class RegexSelectorEngine(SelectorEngine):
    import re

    def select(self, root, selector: str) -> list:
        content = root.raw_content if hasattr(root, "raw_content") else str(root)
        import re
        return re.findall(selector, content)

# Register custom selector engine
register_selector_engine("regex", RegexSelectorEngine())

# Use custom selector engine
engine = get_selector_engine("regex")
matches = engine.select("Email: test@example.com", r"[\w\.-]+@[\w\.-]+")
print(matches)  # ['test@example.com']
```

---

## Summary of Python Module Exports

| Module | Purpose | Key Exports |
| --- | --- | --- |
| `jexflow` | High-level scraper execution | `Scraper`, `JexflowError` |
| `jexflow.parser` | Document parsing & selection | `HTMLDocument`, `JSONDocument`, `XPathSelectorEngine`, `JSONPathSelectorEngine`, `register_document_parser`, `register_selector_engine`, `get_document`, `get_selector_engine` |
| `jexflow.extraction` | Element and field extraction | `ElementExtractor` |
