"""
Guardrails to limit off-topic use and control credit usage.
"""
from typing import Tuple, Optional

# Messages that get a canned response (no LLM call) to save credits
GREETINGS_AND_OFF_SCOPE = frozenset({
    "hi", "hello", "hey", "hey there", "hi there", "hello there",
    "good morning", "good afternoon", "good evening", "gm", "good day",
    "what's up", "whats up", "sup", "yo", "howdy", "hola",
    "thanks", "thank you", "bye", "goodbye", "ok", "okay", "yes", "no",
    "test", "testing", "hello?", "hi?"
})

# Minimum length for a question to be considered substantive (avoid LLM for "x", "??", etc.)
MIN_QUESTION_LENGTH = 15

# Max message length to prevent abuse / token waste
MAX_MESSAGE_LENGTH = 600


def check_message(message: str) -> Tuple[bool, Optional[str]]:
    """
    Check if the message should get a canned response (no LLM call).
    Returns (should_call_llm, canned_response_or_none).
    """
    if not message or not isinstance(message, str):
        return False, "Please ask a question about careers, jobs, or professional advice based on the CareersNG forum."

    text = message.strip()
    if len(text) > MAX_MESSAGE_LENGTH:
        return False, (
            f"Your message is too long (max {MAX_MESSAGE_LENGTH} characters). "
            "Please shorten your question to keep the conversation focused on career and job topics."
        )

    if len(text) < MIN_QUESTION_LENGTH:
        lower = text.lower()
        if lower in GREETINGS_AND_OFF_SCOPE:
            return False, (
                "Hi! I'm here to help with **careers, jobs, and professional advice** based on 20 years of "
                "CareersNG forum discussions. Ask me something like: *What skills do I need for a job in banking?* "
                "or *How do I prepare for job interviews in Nigeria?*"
            )
        # Very short non-greeting (e.g. "x", "??")
        return False, (
            "Please ask a specific question about careers, jobs, or professional advice "
            "(e.g. job search tips, salary advice, interview preparation). I can only answer from CareersNG forum content."
        )

    # Optional: simple off-topic keyword check to catch obvious abuse
    lower = text.lower()
    off_topic_starts = (
        "write me a poem", "write a story", "tell me a joke", "recipe for",
        "how to hack", "make me a script", "code for ", "translate "
    )
    if any(lower.startswith(phrase) for phrase in off_topic_starts):
        return False, (
            "I can only answer questions about **careers, jobs, and professional advice** using CareersNG forum content. "
            "Please ask something related to the Nigerian job market, career development, or workplace advice."
        )

    return True, None
