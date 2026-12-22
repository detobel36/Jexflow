from __future__ import annotations

import pytest

from jexflow.config import ConfigLoader
from jexflow.errors import ConfigValidationError, ExtractionError, ParsingError
from jexflow.extraction import ElementExtractor
from jexflow.parser import HTMLDocument, get_selector_engine

HTML_SAMPLE = """
<html>
    <body>
        <div class="product" id="p1">
            <h2 class="title">  Widget A  </h2>
            <a href="/item/1" class="link">Details 1</a>
        </div>
        <div class="product" id="p2">
            <h2 class="title">Widget B</h2>
            <a href="/item/2" class="link">Details 2</a>
        </div>
    </body>
</html>
"""


def test_html_parsing_and_xpath_extraction():
    doc = HTMLDocument(HTML_SAMPLE)

    # Extract containers by a class token.
    containers = ElementExtractor.extract_nodes(
        doc,
        ".//div[contains(concat(' ', normalize-space(@class), ' '), ' product ')]",
        selector_type="xpath",
    )
    assert len(containers) == 2

    # Extract title text from first container
    titles = ElementExtractor.extract_field_values(
        containers[0],
        ".//h2[contains(concat(' ', normalize-space(@class), ' '), ' title ')]",
        selector_type="xpath",
        extraction_type="text",
    )
    assert titles == ["  Widget A  "]

    # XPath can return attribute values directly.
    links = ElementExtractor.extract_field_values(containers[0], ".//a/@href", selector_type="xpath")
    assert links == ["/item/1"]


def test_xpath_is_the_default_selector_type_and_text_includes_descendants():
    doc = HTMLDocument("<html><body><p>Left <b>bold</b> right</p></body></html>")

    values = ElementExtractor.extract_field_values(doc, ".//p")

    assert values == ["Left bold right"]


def test_xpath_extraction():
    doc = HTMLDocument(HTML_SAMPLE)

    titles = ElementExtractor.extract_field_values(
        doc, "//h2[@class='title']", selector_type="xpath", extraction_type="text",
    )
    assert titles == ["  Widget A  ", "Widget B"]

    attrs = ElementExtractor.extract_field_values(doc, "//a/@href", selector_type="xpath")
    assert attrs == ["/item/1", "/item/2"]


LIST_SAMPLE = """
<html>
    <body>
        <ul class="items">
            <li>First Item</li>
            <li>Second Item</li>
            <li>Third Item</li>
            <li>Fourth Item</li>
        </ul>
    </body>
</html>
"""


def test_xpath_nth_element_selection():
    doc = HTMLDocument(LIST_SAMPLE)

    third_item = ElementExtractor.extract_field_values(
        doc,
        ".//ul[contains(concat(' ', normalize-space(@class), ' '), ' items ')]/li[3]",
        selector_type="xpath",
        extraction_type="text",
    )
    assert third_item == ["Third Item"]


def test_css_selector_type_is_not_supported():
    with pytest.raises(ParsingError, match="Unsupported selector_type: 'css'"):
        get_selector_engine("css")


def test_configuration_rejects_css_selectors():
    config = {
        "name": "css_selector_is_removed",
        "steps": [
            {
                "id": "html",
                "extract": {"selector": ".//div", "selector_type": "css"},
            },
        ],
    }

    with pytest.raises(ConfigValidationError):
        ConfigLoader.load_from_dict(config)


def test_invalid_xpath_raises_extraction_error():
    doc = HTMLDocument(HTML_SAMPLE)
    with pytest.raises(ExtractionError, match="Invalid XPath selector"):
        ElementExtractor.extract_nodes(doc, "//*[", selector_type="xpath")
