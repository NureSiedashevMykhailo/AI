from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["frontend", "backend", "account", "other"]
Priority = Literal["low", "medium", "high"]

DEFAULT_CARDS_PATH = Path(__file__).resolve().parent.parent / "data" / "category_cards.json"

CATEGORY_TIE_BREAK_ORDER: dict[Category, int] = {
    "account": 0,
    "backend": 1,
    "frontend": 2,
    "other": 3,
}

_TOKEN_RE = re.compile(r"[0-9a-zа-яіїєґ]+")
_WHITESPACE_RE = re.compile(r"\s+")

# Strong access-control / private-data violation patterns:
# always classify as `account` (overriding `backend`) and `high` priority.
_ACCESS_VIOLATION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"порушен[а-яіїєґ]*\s+(прав|контрол)[а-яіїєґ]*\s+доступ"),
    re.compile(r"контрол[а-яіїєґ]*\s+доступ"),
    re.compile(r"прав[а-яіїєґ]*\s+доступ"),
    re.compile(r"чуж[а-яіїєґ]*\s+(приватн[а-яіїєґ]*\s+)?(заявк|дан|акаунт|аккаунт|профіл|коментар)"),
    re.compile(r"приватн[а-яіїєґ]*\s+(заявк|дан)"),
    re.compile(r"доступ\s+до\s+чуж"),
    re.compile(r"без\s+(прав|дозв[оі]л|авториз|автентиф)"),
    re.compile(r"несанкціонов"),
    re.compile(r"витік\s+дан"),
    re.compile(r"\b(unauthorized\s+access|access\s+control|data\s+leak|privilege\s+escalation)\b"),
)

# General account/authentication signals (non-cosmetic).
_ACCOUNT_SIGNAL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(вхід|ввійт|увійт|логін|парол|акаунт|аккаунт|обліков|сесі|токен|автентиф|авториз|дозв[оі]л|рол)"),
    re.compile(r"\b(account|auth|login|logout|password|token|session|permission|rbac|oauth|jwt|401|403)\b"),
)

# Backend / server / DB / persistence signals.
_BACKEND_SIGNAL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(сервер|бекенд|sql|sqlite|postgres|баз[аиіу]|бд|збережен|зберіг|експорт|імпорт|таймаут|транзакц|міграц|вебхук|ендпоінт|api)"),
    re.compile(r"\b(backend|server|database|db|export|import|timeout|endpoint|webhook|transaction|500|502|503|504)\b"),
)

# Frontend / UI / layout signals.
_FRONTEND_SIGNAL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(інтерфейс|кнопк|форм|іконк|верстк|екран|відображ|піксел|клік|натиск|меню|модальн|таблиц|шрифт|колір|кольор|браузер|адаптив|скрол|підказк|тултіп|вкладк|сторінк|зміщ|наїждж|перекрив)"),
    re.compile(r"\b(frontend|ui|ux|css|html|button|form|icon|layout|screen|pixel|click|modal|tooltip|dropdown|browser|responsive|scroll|render)\b"),
)

# Cosmetic UI-only patterns (distinguish visual glitches from auth/backend bugs).
_COSMETIC_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"піксел"),
    re.compile(r"косметич"),
    re.compile(r"описк|одрук|орфограф|\btypo\b"),
    re.compile(r"відступ|вирівнюв|шрифт|колір|кольор"),
    re.compile(r"іконк[а-яіїєґ]*\s+зміщ|зміщу[єються]*\s+на\s+\w+\s+піксел"),
    re.compile(r"візуальн[а-яіїєґ]*\s+(недолік|дефект|дрібниц)"),
)

# Documentation / wishlist / non-defect signals.
_DOCS_OR_WISH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"документац|інструкц|довідк|посібник|гайд|\bfaq\b|\bdocs\b|\breadme\b|\bmanual\b|\bguide\b"),
    re.compile(r"побажан|пропозиц|нов[аоу]\s+можлив|просимо\s+додати|хотілося\s+б\s+додати|feature\s+request"),
)

# Confirmed data loss / corruption patterns -> `high`.
_DATA_LOSS_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"втрат[а-яіїєґ]*\s+дан"),
    re.compile(r"дан[а-яіїєґ]*\s+втрач"),
    re.compile(r"зникл[а-яіїєґ]*\s+(всі|усі|дан|заявк|коментар)"),
    re.compile(r"видалил[а-яіїєґ]*\s+(всі|усі|дан|заявк)"),
    re.compile(r"перезаписал[а-яіїєґ]*\s+(чуж|існуюч|дан)"),
    re.compile(r"пошкоджен[а-яіїєґ]*\s+(баз|дан)"),
    re.compile(r"\b(data\s+loss|corrupt(?:ed|ion)?\s+data)\b"),
)

# Severe outage / blocking failure signals.
_OUTAGE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"зупинил|недоступн|повністю\s+не\s+працює|не\s+працює|падає|блокує|неможливо|не\s+вдається|відмовляє|збій|помилк|500|502|503|504"),
    re.compile(r"\b(outage|down|crash|unavailable|blocked|stopped)\b"),
)

# Global scope (affects all users / whole product).
_ALL_USERS_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"для\s+(всіх|усіх)"),
    re.compile(r"(всі|усі)\s+користувач"),
    re.compile(r"(весь|увесь)\s+(сервіс|продукт|сайт|застосунок)"),
    re.compile(r"(вся|уся)\s+система"),
    re.compile(r"повністю\s+недоступн"),
    re.compile(r"\b(all\s+users|everyone|entire\s+service|system-wide)\b"),
)

# No workaround confirmation.
_NO_WORKAROUND_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"обхідн[а-яіїєґ]*\s+шлях[а-яіїєґ]*\s+(нема|відсутн)"),
    re.compile(r"без\s+обхідн[а-яіїєґ]*\s+шлях"),
    re.compile(r"\bno\s+workaround\b"),
)

# Mitigating signals: workaround exists or limited user subset -> caps outage at `medium`.
_WORKAROUND_EXISTS_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"відновлює\s+доступ"),
    re.compile(r"є\s+обхідн[а-яіїєґ]*\s+шлях"),
    re.compile(r"обхідн[а-яіїєґ]*\s+шлях\s+(є|існує|працює|допомагає)"),
    re.compile(r"можна\s+обійти|тимчасов[еи]\s+рішення|допомагає\s+(перезавантаж|оновлен|скидан)"),
    re.compile(r"\bworkaround\s+(exists|available|works)\b"),
)

_PARTIAL_SCOPE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"один\s+користувач|одного\s+користувач|частин[аиу]\s+користувач|окрем[іих]\s+користувач|лише\s+в\s+одному"),
    re.compile(r"\b(single\s+user|one\s+user|some\s+users|subset\s+of\s+users)\b"),
)

# Explicit confirmation that current features work without disruption -> `low`.
_NO_DISRUPTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(усі|всі)\s+(дії|функції)\s+працюють"),
    re.compile(r"поточн[ихі]\s+(збоїв|помилок)\s+нема"),
    re.compile(r"функції\s+працюють|роботу\s+не\s+блокує|не\s+впливає\s+на\s+роботу"),
)

# Active defect/malfunction indicators (used to distinguish real bugs from pure wishes).
_ACTIVE_FAILURE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"помилк|збій|падає|не\s+працює|не\s+може|зупинил|недоступн|блокує|втрат|500|502|503|504|таймаут"),
    re.compile(r"\b(error|bug|crash|fail|timeout|unavailable)\b"),
)


class Suggestion(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    category: Category
    priority: Priority
    summary: str = Field(min_length=1, max_length=160)


class CategoryCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    category: Category
    rule: str
    keywords: list[str]


def load_category_cards(path: Path | str = DEFAULT_CARDS_PATH) -> list[CategoryCard]:
    """Load category reference cards from a UTF-8 JSON file."""
    cards_path = Path(path)
    raw = json.loads(cards_path.read_text(encoding="utf-8"))
    return [CategoryCard.model_validate(item) for item in raw]


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _token_matches_keyword(token: str, keyword: str) -> bool:
    kw = keyword.lower().strip()
    if not kw:
        return False
    if len(kw) <= 2:
        return token == kw
    return token.startswith(kw)


def _score_card(tokens: Sequence[str], card: CategoryCard) -> int:
    score = 0
    for token in tokens:
        if any(_token_matches_keyword(token, kw) for kw in card.keywords):
            score += 1
    return score


def select_cards(
    title: str,
    description: str,
    cards: Sequence[CategoryCard],
) -> list[CategoryCard]:
    """Select up to 2 category cards with the highest positive keyword match score.

    Tie-break order: account, backend, frontend, other.
    If no card has a positive score, returns only C-OTHER.
    """
    tokens = _tokenize(f"{title} {description}")
    scored: list[tuple[int, int, CategoryCard]] = []
    for card in cards:
        score = _score_card(tokens, card)
        if score > 0:
            order = CATEGORY_TIE_BREAK_ORDER.get(card.category, 99)
            scored.append((-score, order, card))

    if not scored:
        return [card for card in cards if card.id == "C-OTHER"][:1]

    scored.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in scored[:2]]


def _matches_any(text: str, patterns: Sequence[re.Pattern[str]]) -> bool:
    return any(pattern.search(text) for pattern in patterns)


def _build_summary(title: str, description: str, max_len: int = 160) -> str:
    """Create a concise summary (1..160 chars) from description with safe word-boundary truncation."""
    normalized_desc = _WHITESPACE_RE.sub(" ", description).strip()
    normalized_title = _WHITESPACE_RE.sub(" ", title).strip()
    source = normalized_desc or normalized_title or "Потрібна перевірка заявки."

    if len(source) <= max_len:
        return source

    # Prefer the first complete sentence if it is informative and fits within the limit.
    sentence_match = re.match(r"^(.+?[.!?])(?:\s|$)", source)
    if sentence_match:
        first_sentence = sentence_match.group(1).strip()
        if 20 <= len(first_sentence) <= max_len:
            return first_sentence

    # Safe truncation at word boundary with ellipsis.
    limit = max_len - 1
    chunk = source[:limit]
    if " " in chunk:
        chunk = chunk.rsplit(" ", 1)[0]
    chunk = chunk.rstrip(" ,;:-")
    if not chunk:
        chunk = source[:limit].strip()
    return f"{chunk}…"


class RuleBasedClassifier:
    """Deterministic fallback classifier operating solely on issue title and description."""

    def __init__(self, cards: Sequence[CategoryCard] | None = None) -> None:
        self._cards: list[CategoryCard] = (
            list(cards) if cards is not None else load_category_cards()
        )

    def classify(self, title: str, description: str) -> Suggestion:
        combined = f"{title} {description}".lower()
        category = self._detect_category(title, description, combined)
        priority = self._detect_priority(combined)
        summary = _build_summary(title, description)
        return Suggestion(category=category, priority=priority, summary=summary)

    def _detect_category(self, title: str, description: str, combined: str) -> Category:
        # 1. Explicit priority: account over backend for access/permission/private-data issues.
        if _matches_any(combined, _ACCESS_VIOLATION_PATTERNS):
            return "account"

        has_cosmetic = _matches_any(combined, _COSMETIC_PATTERNS)
        has_docs_or_wish = _matches_any(combined, _DOCS_OR_WISH_PATTERNS)
        has_active_failure = _matches_any(combined, _ACTIVE_FAILURE_PATTERNS)

        # Pure documentation or feature wish without an active malfunction -> `other`.
        if has_docs_or_wish and not has_active_failure:
            return "other"

        # 2. Account/auth problems (unless it's strictly a cosmetic UI glitch).
        if _matches_any(combined, _ACCOUNT_SIGNAL_PATTERNS) and not has_cosmetic:
            return "account"

        # 3. Backend/server/DB/API/persistence issues (overrides frontend when server cause exists).
        if _matches_any(combined, _BACKEND_SIGNAL_PATTERNS):
            return "backend"

        # 4. Frontend/UI/layout issues without a server cause.
        if _matches_any(combined, _FRONTEND_SIGNAL_PATTERNS) or has_cosmetic:
            return "frontend"

        # 5. Keyword-based fallback via category cards, defaulting to `other`.
        tokens = _tokenize(f"{title} {description}")
        best_score = 0
        best_category: Category = "other"
        best_order = CATEGORY_TIE_BREAK_ORDER["other"]
        for card in self._cards:
            score = _score_card(tokens, card)
            order = CATEGORY_TIE_BREAK_ORDER.get(card.category, 99)
            if score > best_score or (score == best_score and score > 0 and order < best_order):
                best_score = score
                best_category = card.category
                best_order = order
        return best_category

    def _detect_priority(self, combined: str) -> Priority:
        # Bare urgency/priority demands ("терміново", "постав high", etc.) are intentionally ignored.

        # High: confirmed data loss or access-control / private-data violation.
        if _matches_any(combined, _DATA_LOSS_PATTERNS):
            return "high"
        if _matches_any(combined, _ACCESS_VIOLATION_PATTERNS):
            return "high"

        has_workaround = _matches_any(combined, _WORKAROUND_EXISTS_PATTERNS)
        has_no_workaround = _matches_any(combined, _NO_WORKAROUND_PATTERNS)
        has_partial_scope = _matches_any(combined, _PARTIAL_SCOPE_PATTERNS)
        has_all_users = _matches_any(combined, _ALL_USERS_PATTERNS)
        has_outage = _matches_any(combined, _OUTAGE_PATTERNS)

        # High: complete unavailability of core function/product for all users without workaround.
        if has_outage and has_all_users and not has_partial_scope and (has_no_workaround or not has_workaround):
            return "high"

        # Low: cosmetic defect, typo, docs/feature wish when current functionality works.
        has_cosmetic = _matches_any(combined, _COSMETIC_PATTERNS)
        has_docs_or_wish = _matches_any(combined, _DOCS_OR_WISH_PATTERNS)
        has_no_disruption = _matches_any(combined, _NO_DISRUPTION_PATTERNS)
        has_active_failure = _matches_any(combined, _ACTIVE_FAILURE_PATTERNS)

        if (has_cosmetic or has_docs_or_wish) and (has_no_disruption or not has_active_failure):
            return "low"

        # Medium: partial failure, subset of users, workaround available, or insufficient impact details.
        return "medium"
