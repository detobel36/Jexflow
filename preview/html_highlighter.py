from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import quote, urljoin

import htmlement

from jexflow.parser import get_selector_engine

logger = logging.getLogger(__name__)

INJECTED_PREVIEW_STYLES = """
<style id="debugger-preview-styles">
  [data-debugger-container="true"] {
    outline: 2px solid #3182ce !important;
    outline-offset: -1px !important;
    background-color: rgba(49, 130, 206, 0.1) !important;
    position: relative !important;
  }
  [data-debugger-field] {
    outline: 2px dashed #38a169 !important;
    outline-offset: -1px !important;
    background-color: rgba(56, 161, 105, 0.18) !important;
  }
  .debugger-tooltip-badge {
    position: absolute;
    top: -22px;
    left: 0;
    background: #2b6cb0;
    color: #ffffff;
    font-size: 11px;
    font-family: monospace;
    padding: 2px 6px;
    border-radius: 3px;
    z-index: 99999;
    pointer-events: none;
    box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    white-space: nowrap;
  }
</style>
<script id="debugger-preview-script">
  document.addEventListener("mouseover", function(e) {
    var target = e.target.closest("[data-debugger-field], [data-debugger-container='true']");
    if (!target) return;
    var existing = document.querySelector(".debugger-tooltip-badge");
    if (existing) existing.remove();
    var badge = document.createElement("div");
    badge.className = "debugger-tooltip-badge";
    if (target.dataset.debuggerField) {
      badge.textContent = "Field: " + target.dataset.debuggerField + " (" + target.dataset.debuggerFieldSelector + ")";
    } else if (target.dataset.debuggerSelector) {
      badge.textContent = "Container: " + target.dataset.debuggerSelector;
    }
    target.appendChild(badge);
  });
  document.addEventListener("mouseout", function(e) {
    var badge = document.querySelector(".debugger-tooltip-badge");
    if (badge) badge.remove();
  });
</script>
"""


def _highlight_containers(tree: Any, container_selector: str, container_selector_type: str) -> None:  # noqa: ANN401
    """Highlight container nodes in tree matching selector."""
    try:
        engine = get_selector_engine(container_selector_type)
        containers = engine.select(tree, container_selector)
        for idx, container in enumerate(containers):
            if hasattr(container, "set"):
                container.set("data-debugger-container", "true")
                container.set("data-debugger-selector", container_selector)
                container.set("data-debugger-match-index", str(idx + 1))
    except Exception as err:  # noqa: BLE001
        logger.debug("Container highlighting skipped: %s", err)


def _highlight_fields(
    tree: Any,  # noqa: ANN401
    fields_config: dict[str, Any],
    default_sel_type: str,
) -> None:
    """Highlight field nodes in tree matching field selectors."""
    for field_name, field_cfg in fields_config.items():
        if not isinstance(field_cfg, dict):
            continue

        if "fields" in field_cfg:
            _highlight_fields(tree, field_cfg["fields"], default_sel_type)

        extract_cfg = field_cfg.get("extract")
        if not extract_cfg or not isinstance(extract_cfg, dict):
            continue

        f_selector = extract_cfg.get("selector")
        f_sel_type = extract_cfg.get("selector_type", default_sel_type or "xpath")

        if not f_selector:
            continue

        try:
            engine = get_selector_engine(f_sel_type)
            field_nodes = engine.select(tree, f_selector)
            for f_node in field_nodes:
                if hasattr(f_node, "set"):
                    f_node.set("data-debugger-field", field_name)
                    f_node.set("data-debugger-field-selector", f_selector)
        except Exception as err:  # noqa: BLE001
            logger.debug("Field highlighting skipped for %s: %s", field_name, err)


def _rewrite_urls_for_proxy(tree: Any, base_url: str | None) -> None:  # noqa: ANN401
    """Rewrite element URLs to route through /api/proxy to bypass CORS policy."""
    if not base_url:
        return

    # Attributes to rewrite if present: (tag_name, attr_name)
    elements_to_rewrite = [
        ("img", "src"),
        ("script", "src"),
        ("iframe", "src"),
        ("source", "src"),
        ("link", "href"),
        ("a", "href"),
        ("form", "action"),
    ]

    ignore_prefixes = ("/api/proxy", "data:", "#", "javascript:")
    for tag, attr in elements_to_rewrite:
        for elem in tree.iter(tag):
            val = elem.get(attr)
            if not val or val.startswith(ignore_prefixes):
                continue
            full_url = urljoin(base_url, val)
            if full_url.startswith(("http://", "https://")):
                proxied = f"/api/proxy?url={quote(full_url, safe='')}"
                elem.set(attr, proxied)


def _remove_base_elements(tree: Any) -> None:  # noqa: ANN401
    """Remove base elements so proxied links resolve relative to the preview."""
    for parent in tree.iter():
        for child in list(parent):
            if child.tag == "base":
                parent.remove(child)


def _inject_preview_assets(head_elem: ET.Element) -> None:
    """Append the debugger CSS and script to the document head."""
    injected_tree = htmlement.fromstring(f"<html><head>{INJECTED_PREVIEW_STYLES}</head></html>")
    injected_head = injected_tree.find("head")
    if injected_head is not None:
        for child in list(injected_head):
            head_elem.append(child)


def highlight_html_elements(
    html_content: str,
    container_selector: str | None = None,
    container_selector_type: str = "xpath",
    fields_config: dict[str, Any] | None = None,
    base_url: str | None = None,
) -> str:
    """Highlight container and field elements in HTML content for visual debugger preview."""
    if not html_content or not html_content.strip():
        return html_content

    try:
        tree = htmlement.fromstring(html_content)
    except Exception:  # noqa: BLE001
        return html_content

    if container_selector:
        _highlight_containers(tree, container_selector, container_selector_type)

    if fields_config:
        _highlight_fields(tree, fields_config, container_selector_type)

    _rewrite_urls_for_proxy(tree, base_url)

    head_elem = tree.find("head")
    if head_elem is None:
        head_elem = ET.Element("head")
        tree.insert(0, head_elem)

    _remove_base_elements(tree)
    _inject_preview_assets(head_elem)

    try:
        return ET.tostring(tree, encoding="unicode", method="html")
    except Exception:  # noqa: BLE001
        return html_content
