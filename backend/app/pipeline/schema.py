"""JSON schema handed to the vision LLM for structured output.

Gemini accepts an OpenAPI-3 subset as `response_schema`. We keep this
close to the Pydantic models but deliberately loosen a few things the
model gets wrong often: enums are given as plain strings with the allowed
values spelled out in the prompt, and gaskets/bolts are NOT requested from
the model at all. Those are derived in reconciliation from the flanged
joints, which is more reliable than asking the model to count them.
"""

# Enum value lists reused in the prompt so the model sees them in both places.
CATEGORY_VALUES = ["PIPE", "FITTING", "FLANGE", "VALVE", "SUPPORT", "INSTRUMENT"]
END_TYPE_VALUES = ["BW", "SW", "THD", "FLGD", "PE", "BE"]
UNIT_VALUES = ["M", "EA", "NO", "SET"]

MTO_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "drawing_meta": {
            "type": "object",
            "properties": {
                "drawing_no": {"type": "string"},
                "revision": {"type": "string"},
                "line_number": {"type": "string"},
                "nps": {"type": "string"},
                "material_class": {"type": "string"},
                "service": {"type": "string"},
                "sheet": {"type": "string"},
                "project": {"type": "string"},
            },
        },
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "enum": CATEGORY_VALUES},
                    "description": {"type": "string"},
                    "size_nps": {"type": "string"},
                    "schedule_rating": {"type": "string"},
                    "material_spec": {"type": "string"},
                    "end_type": {"type": "string", "enum": END_TYPE_VALUES},
                    "quantity": {"type": "number"},
                    "unit": {"type": "string", "enum": UNIT_VALUES},
                    "length_m": {"type": "number"},
                    "confidence": {"type": "number"},
                    "remarks": {"type": "string"},
                },
                "required": ["category", "description", "size_nps", "quantity", "unit"],
            },
        },
        "field_welds": {
            "type": "integer",
            "description": "Count of field welds (FW) marked on the drawing",
        },
    },
    "required": ["drawing_meta", "items"],
}
