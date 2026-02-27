"""
Validation utilities for AEMON.
"""

from typing import Dict, Any, List


def validate_inputs(input_data: Dict[str, Any]) -> List[str]:
    """
    Validate input data from Google Sheets.

    Args:
        input_data: Input data dictionary

    Returns:
        List of validation errors (empty if valid)
    """
    errors = []

    # Required fields
    required_fields = [
        "Video#-", "title", "description", "keywords",
        "message_to_the_world", "animation_name", "end_frame",
        "desired_duration", "audio_file_path", "upload_required"
    ]

    for field in required_fields:
        if field not in input_data or not input_data[field]:
            errors.append(f"Missing required field: {field}")

    # Validate numeric fields
    numeric_fields = ["end_frame", "desired_duration", "audio_start_point"]
    for field in numeric_fields:
        if field in input_data and input_data[field]:
            try:
                float(input_data[field])
            except (ValueError, TypeError):
                errors.append(f"Invalid numeric value for {field}: {input_data[field]}")

    # Validate boolean fields
    boolean_fields = ["GPT_enabled", "upload_required", "AI_voice"]
    for field in boolean_fields:
        if field in input_data and input_data[field]:
            value = str(input_data[field]).upper()
            if value not in ["TRUE", "FALSE", "YES", "NO", "1", "0"]:
                errors.append(f"Invalid boolean value for {field}: {input_data[field]}")

    return errors
