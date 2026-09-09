"""
Page Inspector & Semantic DOM Extraction for Dhana AI.
Extracts accessible interactive elements, forms, links, and content snapshots
using a DOM-first architecture with stable session ID assignment.
"""

import logging
from typing import Dict, Any, List, Optional

from browser.element_resolver import update_element_registry
from browser.security import sanitize_page_content

logger = logging.getLogger("PageInspector")

DOM_EXTRACTION_SCRIPT = """
() => {
    const isVisible = (el) => {
        if (!el) return false;
        const style = window.getComputedStyle(el);
        if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return false;
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };

    const getFieldLabel = (el) => {
        // 1. aria-label
        const ariaLabel = el.getAttribute('aria-label');
        if (ariaLabel && ariaLabel.trim()) return ariaLabel.trim();

        // 2. aria-labelledby
        const labelledBy = el.getAttribute('aria-labelledby');
        if (labelledBy) {
            const labelEl = document.getElementById(labelledBy);
            if (labelEl && labelEl.textContent && labelEl.textContent.trim()) {
                return labelEl.textContent.trim();
            }
        }

        // 3. associated <label for="...">
        if (el.id) {
            const labelEl = document.querySelector(`label[for="${el.id}"]`);
            if (labelEl && labelEl.textContent && labelEl.textContent.trim()) {
                return labelEl.textContent.trim();
            }
        }

        // 4. parent <label>
        const parentLabel = el.closest('label');
        if (parentLabel && parentLabel.textContent && parentLabel.textContent.trim()) {
            return parentLabel.textContent.trim();
        }

        // 5. Sibling <label> inside the same parent container
        const container = el.parentElement;
        if (container) {
            const siblingLabel = container.querySelector('label');
            if (siblingLabel && siblingLabel.textContent && siblingLabel.textContent.trim()) {
                return siblingLabel.textContent.trim();
            }

            // 6. Preceding sibling element (e.g. <p>, <span>, <div>, <h3> acting as label)
            let prev = el.previousElementSibling;
            while (prev) {
                const tag = prev.tagName.toLowerCase();
                if (['label', 'p', 'span', 'div', 'h3', 'h4', 'h5', 'h6', 'strong'].includes(tag)) {
                    const txt = (prev.textContent || '').trim();
                    if (txt && txt.length > 0 && txt.length < 120) {
                        return txt;
                    }
                }
                prev = prev.previousElementSibling;
            }
        }

        // 7. Grandparent container label if wrapped in a styling div
        const grandParent = container ? container.parentElement : null;
        if (grandParent) {
            const gpLabel = grandParent.querySelector('label, [class*="label"], [id*="label"]');
            if (gpLabel && gpLabel.textContent && gpLabel !== el) {
                const txt = gpLabel.textContent.trim();
                if (txt && txt.length > 0 && txt.length < 120) {
                    return txt;
                }
            }
        }

        // 8. placeholder
        const ph = el.getAttribute('placeholder');
        if (ph && ph.trim()) return ph.trim();

        // 9. name attribute
        const nameAttr = el.getAttribute('name');
        if (nameAttr && nameAttr.trim()) return nameAttr.trim();

        return '';
    };

    const getSurroundingText = (el) => {
        const parent = el.closest('.form-group, .field, div');
        if (parent) {
            const clone = parent.cloneNode(true);
            clone.querySelectorAll('input, select, textarea, button, script, style, svg').forEach(x => x.remove());
            return (clone.textContent || '').replace(/\\s+/g, ' ').trim().substring(0, 150);
        }
        return '';
    };

    // 1. Gather all forms with deep field inspection
    const forms = [];
    document.querySelectorAll('form').forEach((f, formIdx) => {
        const formObj = {
            id: f.id || `form_${formIdx + 1}`,
            name: f.getAttribute('name') || '',
            action: f.getAttribute('action') || '',
            method: (f.getAttribute('method') || 'GET').toUpperCase(),
            fields: [],
            submitButtons: []
        };

        let fieldCounter = 1;
        f.querySelectorAll('input, select, textarea, button').forEach(field => {
            const tag = field.tagName.toLowerCase();
            const type = (field.getAttribute('type') || (tag === 'textarea' ? 'textarea' : tag === 'select' ? 'select' : 'text')).toLowerCase();
            const visible = isVisible(field);

            // Collect submit controls
            if (tag === 'button' || type === 'submit') {
                if (visible) {
                    const btnText = (field.textContent || field.value || '').replace(/\\s+/g, ' ').trim();
                    formObj.submitButtons.push({
                        id: field.id || `btn_${formIdx + 1}_${fieldCounter++}`,
                        type: type,
                        text: btnText,
                        name: field.getAttribute('name') || '',
                        aria_label: field.getAttribute('aria-label') || ''
                    });
                }
                return;
            }

            if (!visible && type !== 'hidden') return;

            const rawLabel = getFieldLabel(field);
            const surrounding = getSurroundingText(field);
            const placeholder = field.getAttribute('placeholder') || '';
            const name = field.getAttribute('name') || '';
            const id = field.id || '';
            const autocomplete = field.getAttribute('autocomplete') || '';
            const disabled = field.disabled || false;
            const required = field.required || field.getAttribute('aria-required') === 'true' || rawLabel.includes('*') || surrounding.includes('*');

            const options = tag === 'select' ? Array.from(field.options).map(o => ({
                text: o.text.trim(),
                value: o.value.trim(),
                selected: o.selected
            })) : [];

            formObj.fields.push({
                field_id: id || name || `field_${formIdx + 1}_${fieldCounter++}`,
                tag: tag,
                type: type,
                name: name,
                id: id,
                label: rawLabel,
                placeholder: placeholder,
                surrounding_text: surrounding,
                autocomplete: autocomplete,
                required: required,
                visible: visible,
                disabled: disabled,
                value: field.value || '',
                checked: field.checked || false,
                options: options
            });
        });

        // Also check if there's a standalone submit button outside or right below the form
        if (formObj.submitButtons.length === 0) {
            const nearbySubmit = f.parentElement ? f.parentElement.querySelector('button[type="submit"], input[type="submit"], button') : null;
            if (nearbySubmit && isVisible(nearbySubmit)) {
                formObj.submitButtons.push({
                    id: nearbySubmit.id || 'btn_submit',
                    type: 'submit',
                    text: (nearbySubmit.textContent || nearbySubmit.value || '').replace(/\\s+/g, ' ').trim(),
                    name: nearbySubmit.getAttribute('name') || '',
                    aria_label: nearbySubmit.getAttribute('aria-label') || ''
                });
            }
        }

        forms.push(formObj);
    });

    // 2. Gather interactive elements for general locator cache
    const elements = [];
    let counter = 1;

    const interactiveSelectors = 'button, a[href], input, select, textarea, [role="button"], [role="link"], [role="checkbox"], [role="menuitem"], [role="tab"]';
    document.querySelectorAll(interactiveSelectors).forEach(el => {
        if (!isVisible(el)) return;

        const tag = el.tagName.toLowerCase();
        let role = el.getAttribute('role') || '';
        if (!role) {
            if (tag === 'a') role = 'link';
            else if (tag === 'button') role = 'button';
            else if (tag === 'input') {
                const t = (el.getAttribute('type') || 'text').toLowerCase();
                role = (t === 'checkbox' || t === 'radio') ? t : (t === 'submit' || t === 'button') ? 'button' : 'textbox';
            } else if (tag === 'textarea') role = 'textbox';
            else if (tag === 'select') role = 'combobox';
        }

        const text = (el.textContent || '').trim().replace(/\\s+/g, ' ').substring(0, 100);
        const label = getFieldLabel(el) || text;
        const placeholder = el.getAttribute('placeholder') || '';
        const href = el.getAttribute('href') || '';
        const type = el.getAttribute('type') || '';
        const name = el.getAttribute('name') || '';

        elements.push({
            id: `elem_${counter++}`,
            tag: tag,
            role: role,
            label: label.substring(0, 120),
            text: text.substring(0, 100),
            placeholder: placeholder,
            href: href,
            type: type,
            name: name,
            value: el.value || '',
            checked: el.checked || false
        });
    });

    // 3. Main readable text snippet
    const clone = document.body.cloneNode(true);
    clone.querySelectorAll('script, style, noscript, svg, nav, footer, header').forEach(s => s.remove());
    const visibleText = (clone.textContent || '').replace(/\\s+/g, ' ').trim().substring(0, 8000);

    return {
        forms: forms,
        elements: elements.slice(0, 100),
        visibleText: visibleText
    };
};
"""


def inspect_page(page, filter_role: Optional[str] = None) -> Dict[str, Any]:
    """
    Performs a deep DOM inspection of the active webpage.
    Returns structured elements, forms, and page context, and updates the session element registry.
    """
    try:
        url = page.url
        title = page.title()

        data = page.evaluate(DOM_EXTRACTION_SCRIPT)
        elements = data.get("elements", [])
        forms = data.get("forms", [])
        raw_text = data.get("visibleText", "")

        update_element_registry(url, elements)

        if filter_role:
            elements = [e for e in elements if e.get("role") == filter_role or e.get("tag") == filter_role]

        links = [
            {"id": e["id"], "text": e["text"] or e["label"], "href": e["href"]}
            for e in elements
            if e.get("role") == "link" and e.get("href") and not e.get("href").startswith("#")
        ][:25]

        sanitized_snippet = sanitize_page_content(raw_text, max_chars=4000)

        return {
            "success": True,
            "page_url": url,
            "title": title,
            "total_elements": len(elements),
            "elements": elements[:50],
            "forms": forms,
            "links": links,
            "content_snippet": sanitized_snippet
        }

    except Exception as e:
        logger.error(f"Error inspecting page: {e}")
        return {
            "success": False,
            "message": f"Failed to inspect page: {str(e)}",
            "page_url": getattr(page, "url", "unknown"),
            "elements": [],
            "forms": []
        }


def extract_page_text(page, selector: Optional[str] = None) -> Dict[str, Any]:
    """Extracts cleaned visible text from the page or a specific container."""
    try:
        if selector:
            target = page.locator(selector).first
            if target.count() > 0:
                raw = target.inner_text()
            else:
                return {"success": False, "message": f"Selector '{selector}' not found on page.", "data": {}}
        else:
            raw = page.locator("body").inner_text()

        cleaned = sanitize_page_content(raw, max_chars=12000)
        return {
            "success": True,
            "page_url": page.url,
            "title": page.title(),
            "text": cleaned,
            "char_count": len(cleaned)
        }
    except Exception as e:
        return {"success": False, "message": f"Text extraction failed: {str(e)}", "data": {}}
