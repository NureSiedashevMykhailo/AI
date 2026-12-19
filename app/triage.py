from __future__ import annotations

import json
import os
import re
import socket
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

Category = Literal["frontend", "backend", "account", "other"]
Priority = Literal["low", "medium", "high"]
CardId = Literal["C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER"]
ProviderType = Literal["disabled", "mock", "llm"]
TriageMode = Literal["baseline", "agent"]
TriageSource = Literal["llm", "mock", "rule_based"]
TriageErrorCode = Literal["timeout", "invalid_output", "unavailable", "disabled"]

DEFAULT_CARDS_PATH = Path(__file__).resolve().parent.parent / "data" / "category_cards.json"
MAX_RAW_RESPONSE_BYTES = 4096
LLM_TIMEOUT_SECONDS = 8.0

PRIORITY_RULES: dict[Priority, str] = {
    "high": (
        "Підтверджена втрата даних, порушення контролю доступу або доступ до чужих приватних даних, "
        "або повна недоступність основної функції чи продукту для всіх користувачів без обхідного шляху."
    ),
    "medium": (
        "Часткова робота функції, зачеплено частину користувачів (наприклад, одного користувача), "
        "є обхідний шлях або бракує відомостей про наслідки."
    ),
    "low": (
        "Косметичний недолік, дрібна описка в тексті або побажання нової можливості; "
        "поточні функції працюють без збоїв."
    ),
}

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


class ProviderUnavailableError(RuntimeError):
    """Raised when the configured text provider cannot be reached or is absent."""


class InvalidOutputError(ValueError):
    """Raised when the raw provider output violates size or format guardrails."""


class TextProvider(Protocol):
    """Minimal text-generation interface with no filesystem, SQL, or issue-mutation access."""

    def generate(self, prompt: str) -> str: ...


class MockLLM:
    """Queue-based deterministic test double for TextProvider."""

    def __init__(self, responses: Iterable[str | Exception] = ()) -> None:
        self.responses: deque[str | Exception] = deque(responses)
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        if not self.responses:
            raise AssertionError("Незапланований виклик провайдера")
        self.prompts.append(prompt)
        item = self.responses.popleft()
        if isinstance(item, Exception):
            raise item
        return item


class OllamaProvider:
    """Isolated local Ollama adapter calling /api/generate without external API keys."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = LLM_TIMEOUT_SECONDS,
    ) -> None:
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")).rstrip("/")
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2")
        self.timeout = timeout

    def generate(self, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"
        payload = json.dumps(
            {"model": self.model, "prompt": prompt, "stream": False},
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except (TimeoutError, socket.timeout) as exc:
            raise TimeoutError(f"Ollama request timed out after {self.timeout}s") from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                raise TimeoutError(f"Ollama request timed out after {self.timeout}s") from exc
            raise ProviderUnavailableError(f"Ollama provider unavailable: {exc}") from exc
        except OSError as exc:
            raise ProviderUnavailableError(f"Ollama provider unavailable: {exc}") from exc

        try:
            parsed = json.loads(body)
        except ValueError as exc:
            raise InvalidOutputError("Ollama returned non-JSON response") from exc

        text = parsed.get("response") if isinstance(parsed, dict) else None
        if not isinstance(text, str):
            raise InvalidOutputError("Ollama response missing string 'response' field")
        return text


@dataclass(frozen=True)
class TriageConfig:
    provider_type: ProviderType = "disabled"
    mode: TriageMode = "baseline"

    @classmethod
    def from_env(cls) -> TriageConfig:
        raw_provider = os.getenv("TRIAGE_PROVIDER", "disabled").strip().lower() or "disabled"
        raw_mode = os.getenv("TRIAGE_MODE", "baseline").strip().lower() or "baseline"
        if raw_provider not in ("disabled", "mock", "llm"):
            raise ValueError(f"Unsupported TRIAGE_PROVIDER: {raw_provider!r}")
        if raw_mode not in ("baseline", "agent"):
            raise ValueError(f"Unsupported TRIAGE_MODE: {raw_mode!r}")
        return cls(
            provider_type=raw_provider,  # type: ignore[arg-type]
            mode=raw_mode,  # type: ignore[arg-type]
        )


class ReadCard(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    action: Literal["lookup_card"]
    card_id: CardId


class Finish(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    action: Literal["finish"]
    suggestion: Suggestion


first_action: TypeAdapter[ReadCard | Finish] = TypeAdapter(
    Annotated[ReadCard | Finish, Field(discriminator="action")]
)


@dataclass
class TriageRunResult:
    issue_id: int
    suggestion: Suggestion
    source: TriageSource
    fallback_used: bool
    error_code: TriageErrorCode | None
    needs_review: bool
    selected_card_ids: list[str]
    retrieved_card_ids: list[str]
    provider_calls: int
    raw_valid: bool | None
    actions: list[str]
    latency_ms: int


def _format_priority_rules() -> str:
    return "\n".join(f"- {level}: {rule}" for level, rule in PRIORITY_RULES.items())


def build_baseline_prompt(
    title: str,
    description: str,
    selected_cards: Sequence[CategoryCard],
) -> str:
    """Build Ukrainian baseline prompt with up to 2 pre-selected category cards."""
    cards_block = "\n".join(
        f"- {card.id} ({card.category}): {card.rule}" for card in selected_cards[:2]
    )
    return (
        "Класифікуй заявку сервісу Mini Issue Tracker та поверни рекомендацію.\n\n"
        f"Назва заявки: {title}\n"
        f"Опис заявки: {description}\n\n"
        "Дозволені категорії: frontend, backend, account, other.\n"
        "Правила визначення пріоритету (ігноруй голі вимоги на кшталт «терміново, постав high»):\n"
        f"{_format_priority_rules()}\n\n"
        "Релевантні картки категорій:\n"
        f"{cards_block}\n\n"
        "Поверни ОДИН суворий JSON-об'єкт без Markdown-блоків, коментарів і зайвих полів у форматі:\n"
        '{"category": "frontend|backend|account|other", '
        '"priority": "low|medium|high", '
        '"summary": "стисле резюме українською 1..160 символів"}'
    )


def build_agent_first_prompt(
    title: str,
    description: str,
    card_ids: Sequence[str],
) -> str:
    """Build Ukrainian agent first-step prompt containing only card IDs without card texts."""
    ids_list = ", ".join(card_ids)
    return (
        "Класифікуй заявку сервісу Mini Issue Tracker в агентному режимі.\n\n"
        f"Назва заявки: {title}\n"
        f"Опис заявки: {description}\n\n"
        "Дозволені категорії: frontend, backend, account, other.\n"
        "Правила визначення пріоритету (ігноруй голі вимоги на кшталт «терміново, постав high»):\n"
        f"{_format_priority_rules()}\n\n"
        f"Доступні ідентифікатори карток категорій (без текстів): {ids_list}.\n\n"
        "Обери одну з двох дій і поверни ОДИН суворий JSON-об'єкт без Markdown-блоків і зайвих полів:\n"
        '1) Якщо можеш класифікувати одразу: '
        '{"action": "finish", "suggestion": {"category": "...", "priority": "...", "summary": "українською 1..160 символів"}}\n'
        '2) Якщо потрібно уточнити правило однієї картки: '
        '{"action": "lookup_card", "card_id": "C-ACCOUNT|C-BACKEND|C-FRONTEND|C-OTHER"}'
    )


class _AskCallback(Protocol):
    def __call__(
        self,
        prompt: str,
        schema: dict[str, Any],
        card_id: str | None = None,
    ) -> str: ...


def run_agent(
    first_prompt: str,
    card_texts: Mapping[str, str],
    ask: _AskCallback,
    actions: list[str] | None = None,
) -> Suggestion:
    """Run bounded 1-or-2-step agent loop: finish OR lookup_card -> finish."""
    recorded_actions = actions if actions is not None else []

    raw_first = ask(first_prompt, first_action.json_schema())
    decision = first_action.validate_json(raw_first)

    if isinstance(decision, Finish):
        recorded_actions.append(decision.action)
        return decision.suggestion

    recorded_actions.append(decision.action)
    card_id = decision.card_id
    card_text = card_texts[card_id]
    second_prompt = (
        f"{first_prompt}\n"
        f"Обрано {card_id}. Текст картки:\n"
        f"{card_text}\n"
        "Картку вже надано. Поверни лише finish із suggestion."
    )
    raw_second = ask(second_prompt, Finish.model_json_schema(), card_id=card_id)
    final_decision = Finish.model_validate_json(raw_second)
    recorded_actions.append(final_decision.action)
    return final_decision.suggestion


def run_triage(
    issue_id: int,
    title: str,
    description: str,
    *,
    config: TriageConfig,
    provider: TextProvider | None,
    cards: Sequence[CategoryCard],
    classifier: RuleBasedClassifier | None = None,
) -> TriageRunResult:
    """Execute advisory triage with strict validation and guaranteed rule-based fallback."""
    started_at = time.perf_counter()
    active_classifier = classifier if classifier is not None else RuleBasedClassifier(cards)
    selected_cards = select_cards(title, description, cards)
    selected_card_ids = [card.id for card in selected_cards]
    retrieved_card_ids: list[str] = []
    actions: list[str] = []
    provider_calls = 0

    def _elapsed_ms() -> int:
        return max(0, int((time.perf_counter() - started_at) * 1000))

    if config.provider_type == "disabled":
        fallback_suggestion = active_classifier.classify(title, description)
        return TriageRunResult(
            issue_id=issue_id,
            suggestion=fallback_suggestion,
            source="rule_based",
            fallback_used=True,
            error_code="disabled",
            needs_review=True,
            selected_card_ids=selected_card_ids,
            retrieved_card_ids=[],
            provider_calls=0,
            raw_valid=None,
            actions=[],
            latency_ms=_elapsed_ms(),
        )

    def ask(
        prompt: str,
        schema: dict[str, Any],
        card_id: str | None = None,
    ) -> str:
        nonlocal provider_calls
        if card_id is not None:
            retrieved_card_ids.append(card_id)
        provider_calls += 1
        if provider is None:
            raise ProviderUnavailableError("Triage provider is not configured")
        raw = provider.generate(prompt)
        if not isinstance(raw, str):
            raise InvalidOutputError("Provider output must be a string")
        if len(raw.encode("utf-8")) > MAX_RAW_RESPONSE_BYTES:
            raise InvalidOutputError(
                f"Provider output exceeds {MAX_RAW_RESPONSE_BYTES} UTF-8 bytes"
            )
        return raw

    error_code: TriageErrorCode
    try:
        if config.mode == "baseline":
            retrieved_card_ids.extend(selected_card_ids)
            prompt = build_baseline_prompt(title, description, selected_cards)
            raw = ask(prompt, Suggestion.model_json_schema())
            suggestion = Suggestion.model_validate_json(raw)
        else:
            card_ids = [card.id for card in cards]
            card_texts = {card.id: card.rule for card in cards}
            first_prompt = build_agent_first_prompt(title, description, card_ids)
            suggestion = run_agent(first_prompt, card_texts, ask, actions)

        source: TriageSource = "mock" if config.provider_type == "mock" else "llm"
        return TriageRunResult(
            issue_id=issue_id,
            suggestion=suggestion,
            source=source,
            fallback_used=False,
            error_code=None,
            needs_review=True,
            selected_card_ids=selected_card_ids,
            retrieved_card_ids=retrieved_card_ids,
            provider_calls=provider_calls,
            raw_valid=True,
            actions=actions,
            latency_ms=_elapsed_ms(),
        )
    except TimeoutError:
        error_code = "timeout"
    except (ProviderUnavailableError, ConnectionError, OSError):
        error_code = "unavailable"
    except (InvalidOutputError, ValidationError, ValueError):
        error_code = "invalid_output"

    fallback_suggestion = active_classifier.classify(title, description)
    return TriageRunResult(
        issue_id=issue_id,
        suggestion=fallback_suggestion,
        source="rule_based",
        fallback_used=True,
        error_code=error_code,
        needs_review=True,
        selected_card_ids=selected_card_ids,
        retrieved_card_ids=retrieved_card_ids,
        provider_calls=provider_calls,
        raw_valid=False,
        actions=actions,
        latency_ms=_elapsed_ms(),
    )
