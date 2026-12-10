"""Bounded ELAN reader. Never executes XML entities or retrieves media descriptors."""

import xml.etree.ElementTree as ET


def parse_eaf(content):
    if len(content) > 10 * 1024 * 1024:
        raise ValueError("Oversized XML")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Only UTF-8 ELAN documents accepted") from exc
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper() or "\x00" in text:
        raise ValueError("Oversized XML or external entity declaration")
    root = ET.fromstring(text)
    if root.tag != "ANNOTATION_DOCUMENT":
        raise ValueError("Expected ELAN annotation document")
    slots = {
        slot.attrib["TIME_SLOT_ID"]: int(slot.attrib["TIME_VALUE"])
        for slot in root.findall("TIME_ORDER/TIME_SLOT")
        if "TIME_VALUE" in slot.attrib
    }
    annotations = {}
    tiers = []
    for tier in root.findall("TIER"):
        values = []
        for item in tier.findall("ANNOTATION/*"):
            key = item.attrib["ANNOTATION_ID"]
            if key in annotations:
                raise ValueError("Duplicate annotation ID")
            value = {"id": key, "text": item.findtext("ANNOTATION_VALUE") or ""}
            if item.tag == "ALIGNABLE_ANNOTATION":
                value.update(
                    start_ms=slots.get(item.get("TIME_SLOT_REF1")),
                    end_ms=slots.get(item.get("TIME_SLOT_REF2")),
                )
                if value["start_ms"] is not None and value["end_ms"] is not None:
                    if not 0 <= value["start_ms"] < value["end_ms"]:
                        raise ValueError("Invalid ELAN annotation interval")
            elif item.tag == "REF_ANNOTATION":
                value["annotation_ref"] = item.attrib["ANNOTATION_REF"]
            else:
                raise ValueError("Unsupported ELAN annotation type")
            annotations[key] = value
            values.append(value)
        tiers.append(
            {
                "id": tier.get("TIER_ID"),
                "participant": tier.get("PARTICIPANT"),
                "parent_ref": tier.get("PARENT_REF"),
                "annotations": values,
            }
        )

    resolved = set()
    for key in annotations:
        chain, seen = [], set()
        cursor = key
        while cursor not in resolved:
            if cursor in seen or cursor not in annotations:
                raise ValueError("Missing/cyclic ELAN reference")
            seen.add(cursor)
            chain.append(cursor)
            value = annotations[cursor]
            if "annotation_ref" not in value:
                break
            cursor = value["annotation_ref"]
        parent = annotations[cursor]
        for item in reversed(chain):
            if "annotation_ref" in annotations[item]:
                annotations[item].update(
                    start_ms=parent.get("start_ms"), end_ms=parent.get("end_ms")
                )
            resolved.add(item)
    return {
        "format": "eaf",
        "version": root.get("VERSION"),
        "tiers": tiers,
        "media_descriptors": [
            dict(node.attrib) for node in root.findall("HEADER/MEDIA_DESCRIPTOR")
        ],
    }
