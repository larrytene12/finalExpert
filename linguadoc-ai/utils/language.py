# ============================================================
# utils/language.py
# ============================================================
# Centralized registry of all 30 supported languages.
# Used by the Gradio dropdown and the system prompt builder.
# ============================================================

# Ordered list of 30 supported languages.
# The first entry is the default language shown in the UI.
SUPPORTED_LANGUAGES = [
    "Indonesian",
    "English",
    "Arabic",
    "Japanese",
    "French",
    "Spanish",
    "Portuguese",
    "German",
    "Chinese (Simplified)",
    "Chinese (Traditional)",
    "Korean",
    "Italian",
    "Dutch",
    "Russian",
    "Turkish",
    "Hindi",
    "Bengali",
    "Urdu",
    "Persian",
    "Thai",
    "Vietnamese",
    "Polish",
    "Swedish",
    "Norwegian",
    "Danish",
    "Finnish",
    "Greek",
    "Hebrew",
    "Malay",
    "Swahili",
]

# Default language selection for the dropdown widget
DEFAULT_LANGUAGE = "Indonesian"
