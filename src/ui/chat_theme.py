"""Styles for the chat page. Owner: UI. Injected only on the chat page.

Pill and card rules target containers the chat page names with `key=`
(Streamlit renders them with the class `st-key-<key>`). The page-level rules
(hidden avatars, right-aligned user messages, a rounded compact chat input)
use Streamlit's `data-testid` attributes because Streamlit has no option for
them. If an update renames them, the page falls back to the default chat look.
No Streamlit import here.
"""

from src.ui.chat_support import topic_slug

# One hue per topic (OKLCH). Pills are grey at rest; the hue shows on hover,
# on the open pill, and on the topic tag inside the card.
TOPIC_HUES = {
    "Personal Life": 350,
    "Strategy Development": 268,
    "Timing": 195,
    "Risk Management": 40,
    "Adaptability": 145,
    "Psychology": 305,
    "Financial Ratios": 85,
}

_REST_BG = "oklch(0.968 0.005 268)"
_REST_INK = "oklch(0.50 0.02 268)"
_HOVER_BG = "oklch(0.945 0.008 268)"
_INK = "oklch(0.23 0.025 268)"
_LINE = "oklch(0.90 0.008 268)"
_FOCUS = "oklch(0.55 0.17 268)"
_PRIMARY = "oklch(0.40 0.15 268)"
_PRIMARY_SOFT = "oklch(0.955 0.025 268)"
_EASE = "cubic-bezier(0.22, 1, 0.36, 1)"
_INPUT_LINE = "oklch(0.91 0.004 268)"
_INPUT_LINE_FOCUS = "oklch(0.82 0.006 268)"
_SEND_BG = "oklch(0.93 0.004 268)"
_SEND_BG_HOVER = "oklch(0.89 0.006 268)"
_SEND_IDLE = "oklch(0.72 0.006 268)"

_PILL = '[class*="st-key-src-"] button'
_STARTER = '[class*="st-key-starters"] button'
_SUGGEST = '[class*="st-key-suggest"] button'  # #19 suggested questions
_DATACHIP = '[class*="st-key-datachip"] button'  # #19 stock data chip under an answer

_BASE = f"""
{_PILL}, {_STARTER} {{
  border-radius: 999px;
  border: 1px solid transparent;
  background: {_REST_BG};
  color: {_REST_INK};
  min-height: 0;
  padding: 3px 10px;
  line-height: 1.3;
  box-shadow: none;
  transition: background-color 160ms {_EASE}, color 160ms {_EASE}, border-color 160ms {_EASE};
}}
{_PILL} p, {_STARTER} p {{
  font-size: 0.75rem;
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}
{_PILL}:focus-visible, {_STARTER}:focus-visible {{
  outline: 2px solid {_FOCUS};
  outline-offset: 2px;
}}
{_STARTER} p {{ font-size: 0.8rem; }}
{_STARTER}:hover {{
  background: {_PRIMARY_SOFT};
  color: {_PRIMARY};
  border-color: transparent;
}}
[class*="st-key-src-other-"] button:hover,
[class*="st-key-src-other-"] button[aria-expanded="true"] {{
  background: {_HOVER_BG};
  color: {_INK};
}}
.src-card {{ font-size: 0.86rem; line-height: 1.5; color: {_INK}; max-width: 360px; }}
.src-tag {{
  display: inline-block;
  font-size: 0.7rem;
  font-weight: 600;
  border-radius: 999px;
  padding: 1px 8px;
  margin-bottom: 6px;
  background: {_HOVER_BG};
  color: {_INK};
}}
.src-card .src-q {{ font-weight: 700; font-size: 0.9rem; line-height: 1.35; margin: 0 0 5px; }}
.src-card .src-a {{ margin: 0; }}
.src-card .src-foot {{
  margin: 9px 0 0;
  padding-top: 8px;
  border-top: 1px solid {_LINE};
  font-size: 0.72rem;
  color: {_REST_INK};
}}
[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"] {{ display: none; }}
[data-testid="stChatMessage"] {{ background: transparent; padding: 0.25rem 0; }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
  width: fit-content;
  max-width: 80%;
  margin-left: auto;
  padding: 0.35rem 0.75rem;
  border-radius: 0.75rem;
  background: {_REST_BG};
}}
[data-testid="stChatInput"] > div {{
  background: #ffffff;
  border: 1px solid {_INPUT_LINE};
  border-radius: 1.5rem;
  padding: 4px 6px 4px 16px;
  box-shadow: 0 1px 2px oklch(0 0 0 / 0.03), 0 4px 14px oklch(0 0 0 / 0.05);
  transition: border-color 160ms {_EASE}, box-shadow 160ms {_EASE};
}}
[data-testid="stBottomBlockContainer"] {{ padding-bottom: 20px; }}
/* Pinned input (after the first question) is a little less rounded. */
[data-testid="stBottomBlockContainer"] [data-testid="stChatInput"] > div {{
  border-radius: 1rem;
}}
[data-testid="stChatInput"] > div:focus-within {{
  border-color: {_INPUT_LINE_FOCUS};
  box-shadow: 0 1px 2px oklch(0 0 0 / 0.04), 0 6px 18px oklch(0 0 0 / 0.07);
}}
[data-testid="stChatInputSubmitButton"] {{
  border-radius: 0.6rem;
  border: none;
  background: {_SEND_BG};
  color: {_INK};
}}
[data-testid="stChatInputSubmitButton"]:hover {{ background: {_SEND_BG_HOVER}; }}
[data-testid="stChatInputSubmitButton"]:disabled {{
  background: transparent;
  color: {_SEND_IDLE};
}}
/* #19: suggested questions above the input (they fill it; nothing is sent) */
{_SUGGEST} {{
  border-radius: 999px;
  border: 1px solid transparent;
  background: {_REST_BG};
  color: {_REST_INK};
  min-height: 0;
  padding: 3px 10px;
  box-shadow: none;
  transition: background-color 160ms {_EASE}, color 160ms {_EASE};
}}
/* Dashboard: tinted "Chat about TICKER" beside Analyze (quieter than the primary) */
.st-key-chat-about button {{
  background: {_PRIMARY_SOFT};
  color: {_PRIMARY};
  border: 1px solid transparent;
  box-shadow: none;
  transition: background-color 160ms {_EASE};
}}
.st-key-chat-about button p {{ font-size: 0.85rem; font-weight: 600; }}
.st-key-chat-about button:hover {{ background: oklch(0.93 0.04 268); color: {_PRIMARY}; }}
.st-key-chat-about button:focus-visible {{ outline: 2px solid {_FOCUS}; outline-offset: 2px; }}
{_SUGGEST} p {{ font-size: 0.78rem; line-height: 1.3; }}
{_SUGGEST}:hover {{ background: {_PRIMARY_SOFT}; color: {_PRIMARY}; border-color: transparent; }}
{_SUGGEST}:focus-visible {{ outline: 2px solid {_FOCUS}; outline-offset: 2px; }}
/* The attached stock, shown like a file: icon | ticker + subtitle | close */
[class*="st-key-attach"] {{
  background: #ffffff;
  border: 1px solid {_LINE};
  border-radius: 12px;
  padding: 6px 6px 6px 10px;
  gap: 10px !important;
  width: fit-content !important;
  margin-bottom: -8px; /* a little closer to the input it belongs to */
  box-shadow: 0 1px 2px oklch(0 0 0 / 0.04);
}}
[class*="st-key-attach"] .att-icon {{
  width: 30px; height: 30px; border-radius: 8px; display: grid; place-items: center;
  background: {_PRIMARY}; color: #ffffff; font-size: 15px;
}}
[class*="st-key-attach"] .att-name {{ font-weight: 700; font-size: 0.85rem; line-height: 1.1; color: {_INK}; }}
[class*="st-key-attach"] .att-sub {{ font-size: 0.72rem; color: {_REST_INK}; }}
[class*="st-key-attach"] button {{ min-height: 0; padding: 2px 4px; color: {_REST_INK}; }}
[class*="st-key-attach"] button:hover {{ color: {_INK}; }}
/* Stock data chip under an answer: outlined, set apart from the grey Q&A pills,
   in the same type as the pills */
{_DATACHIP} {{
  border-radius: 8px;
  border: 1px solid {_PRIMARY};
  background: #ffffff;
  color: {_PRIMARY};
  min-height: 0;
  padding: 3px 10px;
  line-height: 1.3;
  box-shadow: none;
}}
{_DATACHIP} p {{ font-size: 0.75rem; line-height: 1.3; white-space: nowrap; }}
{_DATACHIP}:hover, {_DATACHIP}[aria-expanded="true"] {{ background: {_PRIMARY_SOFT}; }}
{_DATACHIP}:focus-visible {{ outline: 2px solid {_FOCUS}; outline-offset: 2px; }}
/* "Attached" tag on the user's question: bottom-right, overlapping the bubble's edge */
[data-testid="stChatMessage"]:has([class*="st-key-msgatt"]) {{
  overflow: visible;
  margin-bottom: 14px;
  padding-bottom: 0.6rem !important;
}}
[data-testid="stChatMessage"]:has([class*="st-key-msgatt"]) {{ position: relative; }}
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-msgatt"]) {{
  position: absolute !important;
  left: auto !important;
  right: 10px !important;
  bottom: -13px;
  width: fit-content !important;
  z-index: 1;
}}
[class*="st-key-msgatt"], [class*="st-key-msgatt"] * {{ width: fit-content !important; }}
.msg-att {{
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 0.72rem; font-weight: 600; color: {_PRIMARY};
  background: #ffffff; border: 1px solid {_LINE}; border-radius: 8px; padding: 2px 8px;
}}
@media (prefers-reduced-motion: reduce) {{
  {_SUGGEST}, {_PILL}, {_STARTER}, [data-testid="stChatInput"] > div {{ transition: none; }}
}}
"""


def _topic_rules(label: str, hue: int) -> str:
    slug = topic_slug(label)
    scope = f'[class*="st-key-src-{slug}-"] button'
    fill = f"oklch(0.955 0.035 {hue})"
    tag_fill = f"oklch(0.925 0.05 {hue})"
    ink = f"oklch(0.38 0.10 {hue})"
    ring = f"oklch(0.78 0.08 {hue})"
    return f"""
{scope}:hover, {scope}[aria-expanded="true"] {{ background: {fill}; color: {ink}; }}
{scope}[aria-expanded="true"] {{ border-color: {ring}; }}
.src-tag.topic-{slug} {{ background: {tag_fill}; color: {ink}; }}
"""


def chat_css() -> str:
    """The chat tab's one <style> block."""
    topics = "".join(_topic_rules(label, hue) for label, hue in TOPIC_HUES.items())
    return f"<style>{_BASE}{topics}</style>"
