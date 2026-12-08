"""Issue #17: scoped chat styles. No Streamlit, no browser."""

import re

from src.ui.chat_support import topic_slug
from src.ui.chat_theme import TOPIC_HUES, chat_css


def test_hues_match_spec():
    assert TOPIC_HUES == {
        "Personal Life": 350,
        "Strategy Development": 268,
        "Timing": 195,
        "Risk Management": 40,
        "Adaptability": 145,
        "Psychology": 305,
        "Financial Ratios": 85,
    }


def test_every_topic_has_rules():
    css = chat_css()
    for label, hue in TOPIC_HUES.items():
        slug = topic_slug(label)
        assert f"st-key-src-{slug}-" in css
        assert f".src-tag.topic-{slug}" in css
        assert f" {hue})" in css


def test_css_is_scoped_and_accessible():
    css = chat_css()
    assert css.startswith("<style>") and css.rstrip().endswith("</style>")
    assert "prefers-reduced-motion" in css
    assert "st-key-src-other-" in css
    # Every rule that styles buttons is scoped to one of our keyed containers,
    # so nothing else in the app (e.g. the dashboard tab) changes.
    selectors = re.findall(r"([^{}]+)\{", css.replace("<style>", ""))
    button_selectors = [s for s in selectors if "button" in s]
    assert button_selectors
    for group in button_selectors:
        for selector in group.split(","):
            if "button" in selector:
                assert "st-key-" in selector, selector.strip()


def test_hides_avatars_and_bubbles_user_messages():
    # The only page-level rules: Streamlit has no option to drop avatars or
    # right-align the user's messages. Layout and centering are native.
    css = chat_css()
    assert '[data-testid="stChatMessageAvatarUser"]' in css
    assert '[data-testid="stChatMessageAvatarAssistant"]' in css
    assert ':has([data-testid="stChatMessageAvatarUser"])' in css


def test_chat_input_is_rounded_and_compact():
    css = chat_css()
    assert '[data-testid="stChatInput"] > div' in css
    assert "border-radius: 1.5rem" in css
    assert '[data-testid="stChatInputSubmitButton"]' in css


def test_user_bubble_is_tight():
    css = chat_css()
    bubble = css.split(':has([data-testid="stChatMessageAvatarUser"]) {', 1)[1].split("}", 1)[0]
    assert "border-radius: 0.75rem" in bubble
    assert "padding: 0.35rem 0.75rem" in bubble
