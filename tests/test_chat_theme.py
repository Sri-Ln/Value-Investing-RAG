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


def _rule(css: str, selector: str) -> str:
    return css.split(selector + " {", 1)[1].split("}", 1)[0]


def test_chat_input_is_subtle():
    css = chat_css()
    box = _rule(css, '[data-testid="stChatInput"] > div')
    assert "background: #ffffff" in box
    assert "box-shadow:" in box
    # Focus darkens the border a little instead of the app's navy primary.
    focus = _rule(css, '[data-testid="stChatInput"] > div:focus-within')
    assert "border-color:" in focus and "263d97" not in focus
    # Send button: quiet when empty, a soft grey once there is text.
    send = _rule(css, '[data-testid="stChatInputSubmitButton"]')
    assert "border-radius: 0.6rem" in send
    assert '[data-testid="stChatInputSubmitButton"]:disabled' in css


def test_user_bubble_is_tight():
    css = chat_css()
    bubble = css.split(':has([data-testid="stChatMessageAvatarUser"]) {', 1)[1].split("}", 1)[0]
    assert "border-radius: 0.75rem" in bubble
    assert "padding: 0.35rem 0.75rem" in bubble


def test_pinned_input_is_less_rounded_than_welcome_input():
    css = chat_css()
    assert "border-radius: 1.5rem" in _rule(css, '[data-testid="stChatInput"] > div')
    pinned = _rule(css, '[data-testid="stBottomBlockContainer"] [data-testid="stChatInput"] > div')
    assert "border-radius: 1rem" in pinned


def test_pinned_input_sits_close_to_the_bottom():
    css = chat_css()
    assert "padding-bottom: 20px" in _rule(css, '[data-testid="stBottomBlockContainer"]')


def test_stock_chip_suggestions_data_chip_and_message_tag_are_styled():
    css = chat_css()
    for key in ("attach", "suggest", "datachip", "msgatt"):
        assert f'[class*="st-key-{key}' in css
    assert "stock-tag" not in css


def test_chat_about_button_is_tinted_not_outlined():
    css = chat_css()
    rule = re.search(r"\.st-key-chat-about button \{([^}]*)\}", css)
    assert rule, "no rule for the dashboard's Chat about button"
    body = rule.group(1)
    assert "background: oklch(0.955 0.025 268)" in body  # soft primary tint
    assert "color: oklch(0.40 0.15 268)" in body
    assert "border: 1px solid transparent" in body
    assert ".st-key-chat-about button:hover" in css
    assert ".st-key-chat-about button:focus-visible" in css
