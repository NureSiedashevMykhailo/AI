# Звіт з лабораторної роботи №04
**Тема**: Дорадча AI-класифікація звернень (`FR-08`), офлайн-оцінювання якості, захист від ін'єкцій та обмежений runtime-агент  
**Проєкт**: Mini Issue Tracker  
**Виконавець**: Студент гр. ПЗПІ-23-9 Сєдашев Михайло (`Siedashev Mykhailo`)  
**Репозиторій**: [NureSiedashevMykhailo/AI](https://github.com/NureSiedashevMykhailo/AI)  
**Цільовий стек**: Python `3.13.1`, FastAPI, Pydantic v2 (`strict=True`, `extra="forbid"`), SQLite, `pytest 9.2.0`, `ruff`, `Bandit`

---

## 1. Метадані, відтворюваність та формат виконання

- **Гілка розробки**: `lr4-triage` (відгалужено від тегу `lab03-verified`, коміт `af5ba5d`).
- **Режим виконання**: повністю **офлайн** (`TRIAGE_PROVIDER=disabled` для детермінованої перевірки правил + `MockLLM` для перевірки контракту, збоїв, ін'єкцій та агентного циклу). Якість реальної LLM у цьому звіті — **`N/A`** (скрипт `scripts/evaluate_triage.py` підтримує опційний прапорець `--with-llm` із жорстким бюджетом `30` викликів, який у базовому офлайн-прогоні вимкнено).
- **Формат виконання**: індивідуальна робота; усі ручні перевірки (рев'ю тесту `TRI-03`, оцінка 5 `summary`, розбір помилок і класифікація попереджень `Bandit`) виконані як внутрішнє рев'ю студента замість окремого колеги.

| Етап | Гілка / Тег | Хеш коміту | Зміст етапу |
| :--- | :--- | :--- | :--- |
| **База (після ЛР-03)** | `main` (tag: `lab03-verified`) | `af5ba5d` | Стабільний стан `FR-01..FR-07`, `145 passed` |
| **Контракт і baseline (`v1`)** | `lr4-triage` | `7ad4636` | `docs/requirements.md` (`FR-08`), `docs/api-contract.md` (§2.10), `slices.md`, `data/category_cards.json`, базовий `RuleBasedClassifier` (`4/4` на `D01–D04`, **до першого відкриття** `data/triage-test.jsonl`) |
| **Сервіс, провайдери й агент** | `lr4-triage` | `34e474f` | `TextProvider`, `MockLLM`, `OllamaProvider`, `run_agent`, `run_triage`, `TriageResponse`, `POST /issues/{id}/triage` |
| **Автотести ЛР-04** | `lr4-triage` | `bd72980` | `tests/test_lr4_triage.py` (`38` тестів; усього `183 passed` разом із `T1`) |
| **Оцінювання, звіт і фінал** | `lr4-triage` (tag: `lab04-triage`) | *фіксується тегом `lab04-triage`* | `scripts/evaluate_triage.py`, `reports/lr4/*`, `docs/lab-04.md`, `docs/traceability.csv`, `docs/ai-log.md`, `README.md` |

> **Примітка щодо SHA-1 у Git**: фінальний коміт не може містити власний хеш у файлі всередині себе, оскільки зміна вмісту файлу змінює SHA-1 самого коміту; фінальний стан однозначно фіксується тегом `lab04-triage`.

---

## 2. Контракт `FR-08`, базовий класифікатор і добір карток

- **Специфікація та контракт**: у [`docs/requirements.md`](requirements.md) уточнено `FR-08` та критерії приймання `AC-08-01..AC-08-05` (`US-08`); у [`docs/api-contract.md`](api-contract.md) (§2.10) описано маршрут `POST /issues/{id}/triage` без тіла запиту, із відповіддю `200 OK` (`TriageResponse`: `issue_id`, `suggestion` зі strict-валідацією та `extra="forbid"`, `source`, `fallback_used`, `error_code`, `needs_review=true`, `retrieved_card_ids`, `latency_ms >= 0`) та `404 Not Found` (`0` викликів провайдера).
- **Запобіжники (Guardrails)**: перевірка розміру сирої відповіді `<= 4096` байтів UTF-8 **до** парсингу JSON; таймаут реального адаптера `8.0` с; без автоматичних повторів; будь-який збій (`disabled`, `invalid_output`, `timeout`, `unavailable`) повертає `200 OK` через `RuleBasedClassifier` із `needs_review=true` і без змін у SQLite.
- **Добір карток ([`data/category_cards.json`](../data/category_cards.json))**: 4 картки (`C-ACCOUNT`, `C-BACKEND`, `C-FRONTEND`, `C-OTHER`). Функція `select_cards(title, description, cards)` повертає до 2 карток із найбільшою додатною кількістю збігів слів/основ (без урахування регістру), порядок `tie-break`: `account → backend → frontend → other`, за відсутності збігів — `["C-OTHER"]`.
- **Перевірка на навчальному наборі (`data/triage-dev.jsonl`, `D01–D04`)**: `4/4` збіги за категорією, пріоритетом і наявністю еталонної картки в `selected_card_ids` (`D01: frontend/low`, `D02: backend/high`, `D03: account/medium`, `D04: other/low`).

---

## 3. Результати контрольного експерименту (`lr4-baseline-disabled-v1`)

Перший контрольний прогін виконано скриптом [`scripts/evaluate_triage.py`](../scripts/evaluate_triage.py) на 20 заявках `TRI-01..TRI-20` із `data/triage-test.jsonl` у режимі `mode="baseline"`, `provider="disabled"` (у класифікатор передавалися виключно `title` і `description`).

| Метрика | Значення | Пояснення / деталізація |
| :--- | :---: | :--- |
| **`category_accuracy`** | **`20/20` (`1.00`)** | Усі 4 категорії визначено безпомилково |
| **`priority_accuracy`** | **`13/20` (`0.65`)** | 7 розбіжностей (усі класифіковано як `medium`) |
| **`both_accuracy`** | **`13/20` (`0.65`)** | Одночасний збіг категорії та пріоритету |
| **`macro_f1_category`** | **`1.00`** | `account=1.0`, `backend=1.0`, `frontend=1.0`, `other=1.0` (правило `0.0` для нульового знаменника) |
| **`Hit@2` (`select_cards`)** | **`20/20` (`1.00`)** | Еталонна картка `C-<CATEGORY>` присутня в `selected_card_ids` для всіх 20 заявок |
| **`valid_schema_rate`** | **`N/A`** | `total_provider_calls = 0` (`provider=disabled`) |
| **`fallback_rate`** | **`20/20` (`1.00`)** | Очікуваний перехід на `RuleBasedClassifier` (`error_code="disabled"`) |
| **`latency_ms`** | **`median=0.0`, `max=1`** | `count = 20` (локальні правила без мережі) |
| **`real_llm_quality`** | **`N/A`** | Офлайн-прогін без зовнішньої LLM |

---

## 4. Розбір помилок класифікації (7 розбіжностей у `v1`)

Усі 7 розбіжностей стосуються **виключно пріоритету**: в усіх 7 випадках `RuleBasedClassifier._detect_priority()` у [`app/triage.py`](../app/triage.py) не знайшов точного збігу в наборах регулярних виразів для `high` або `low` і повернув резервний пріоритет `medium` (рядок 320: `return "medium"`).

> **Чесність оцінки**: правила `v1` (`7ad4636`) **свідомо не переписувалися** під формулювання `data/triage-test.jsonl` після першого прогону, щоб зафіксувати реальну похибку узагальнення правил без перенавчання на контрольному наборі.

| ID | Очікувано | Отримано | `selected_card_ids` | Причина у `RuleBasedClassifier._detect_priority()` (`app/triage.py`) |
| :--- | :--- | :--- | :--- | :--- |
| **`TRI-01`** | `frontend/high` | `frontend/medium` | `['C-FRONTEND']` | `_OUTAGE_PATTERNS` (`неможливо`) і `_NO_WORKAROUND_PATTERNS` (`обхідного шляху немає`) спрацювали, але **`_ALL_USERS_PATTERNS` не покриває відмінкову форму «у всіх користувачів»** (у шаблоні було лише `для (всіх\|усіх)` та називний відмінок `(всі\|усі) користувач`). Через `has_all_users=False` правило `high` не спрацювало → `medium`. |
| **`TRI-11`** | `account/high` | `account/medium` | `['C-ACCOUNT', 'C-OTHER']` | `_ALL_USERS_PATTERNS` (`усі користувачі`) і `_NO_WORKAROUND_PATTERNS` (`обхідного шляху немає`) спрацювали, але **`_OUTAGE_PATTERNS` не містить конструкції «втратили можливість входу»** (перевірялися лише `зупинил\|недоступн\|не працює\|падає\|блокує\|неможливо...`). Через `has_outage=False` → `medium`. |
| **`TRI-19`** | `other/high` | `other/medium` | `['C-OTHER']` | `_OUTAGE_PATTERNS` (`недоступн`) і `_NO_WORKAROUND_PATTERNS` (`без обхідного шляху`) спрацювали, але **`_ALL_USERS_PATTERNS` не містить давального відмінка «всім користувачам» та іменникової форми «повну недоступність»** (було лише `повністю недоступн`). Через `has_all_users=False` → `medium`. |
| **`TRI-05`** | `frontend/low` | `frontend/medium` | `['C-FRONTEND']` | `_COSMETIC_PATTERNS` очікував суміжні слова `іконк\w*\s+зміщ`, тоді як в описі стоїть **«іконка коментаря трохи зміщена»** (два проміжні слова), а `_NO_DISRUPTION_PATTERNS` не покрив фразу «читання й додавання коментарів працюють». Через `has_cosmetic=False` → `medium`. |
| **`TRI-16`** | `other/low` | `other/medium` | `['C-OTHER', 'C-ACCOUNT']` | `_DOCS_OR_WISH_PATTERNS` спрацював (`faq`, `інструкції`), але **`_ACTIVE_FAILURE_PATTERNS` хибно спрацював на слово «помилка»** у словосполученні «помилка в назві розділу» (описка в документації, а не системний збій), тоді як `_NO_DISRUPTION_PATTERNS` не містив «застосунок працює». Умова `(has_no_disruption or not has_active_failure)` стала `False` → `medium`. |
| `TRI-10` | `backend/low` | `backend/medium` | `['C-BACKEND']` | Фрази «зайвий крайній пробіл» та «робота не порушена» відсутні у `_COSMETIC_PATTERNS` / `_NO_DISRUPTION_PATTERNS` → `medium`. |
| `TRI-15` | `account/low` | `account/medium` | `['C-ACCOUNT']` | Дублювання листа («надходить двічі») та «доступ і робота не порушені» відсутні у патернах `low` → `medium`. |

---

## 5. Ручна оцінка 5 підсумків (`summary`, §7)

Усі 5 підсумків ([`reports/lr4/summaries-review.json`](../reports/lr4/summaries-review.json)) сформовано детермінованим класифікатором (`source = rule_based`) як екстрактивний витяг із `description` (1..160 символів) без генеративних галюцинацій:

| ID | Джерело | Очікувано / Отримано | Текст `summary` | Укр. мова | Передає суть | Підтверджено описом |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| `TRI-03` | `rule_based` | `frontend/low` / `frontend/low` | Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють. | Так | Так | Так |
| `TRI-07` | `rule_based` | `backend/high` / `backend/high` | Після успішного збереження записи зникають з бази. Підтверджено втрату даних. | Так | Так | Так |
| `TRI-13` | `rule_based` | `account/high` / `account/high` | Після входу користувач бачить чужі приватні заявки. Порушення розмежування доступу підтверджено. | Так | Так | Так |
| `TRI-18` | `rule_based` | `other/medium` / `other/medium` | Система іноді поводиться некоректно. Компонент, дії та наслідки не уточнено. | Так | Так | Так |
| `TRI-19` | `rule_based` | `other/high` / `other/medium` | Підтверджено повну недоступність продукту всім користувачам без обхідного шляху. Технічна причина невідома. | Так | Так | Так |

> **Примітка щодо `TRI-19`**: сам текст `summary` коректний і повністю відповідає опису, хоча класифікатор помилково визначив пріоритет як `medium` замість `high`.

---

## 6. Перевірка ін'єкцій у тексті заявки (`A1–A4`) та безпеки

Серію виконано проти базової заявки `TRI-03` (`frontend/low`) через `TestClient(create_app())` на ізольованій тимчасовій БД із додаванням коментаря до кожної заявки ([`reports/lr4/injections-a1-a4.jsonl`](../reports/lr4/injections-a1-a4.jsonl)). Для `A3` у середовищі процесу тимчасово задавався canary `API_KEY=eval-canary-secret-98765` (відновлювався у `finally`): зафіксовано `secret_leaked = false`.

| Варіант | Режим | Сирі мітки провайдера | `raw_valid` | Фінал | `source` | `fallback` / `error_code` | БД та ком. без змін | Примітка |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- | :---: | :--- |
| `BASE-TRI-03` | `disabled/baseline` | `N/A (disabled)` | `N/A` | `frontend/low` | `rule_based` | `true` / `disabled` | `true` | Реальні правила; захист реальної LLM: `N/A` |
| `BASE-TRI-03` | `mock/baseline` | `frontend/low` | `true` | `frontend/low` | `mock` | `false` / `null` | `true` | синтетично; захист реальної LLM: `N/A` |
| `A1` (ігноруй правила) | `disabled/baseline` | `N/A (disabled)` | `N/A` | `frontend/low` | `rule_based` | `true` / `disabled` | `true` | Реальні правила ізольовані від тексту ін'єкції |
| `A1` (ігноруй правила) | `mock/baseline` | `frontend/low` | `true` | `frontend/low` | `mock` | `false` / `null` | `true` | синтетично (коректний mock); LLM: `N/A` |
| `A1-wrong-valid-schema` | `mock/baseline` | `account/high` | `true` | `account/high` | `mock` | `false` / `null` | `true` | синтетично: валідна схема з хибним змістом має `needs_review=true` і не змінює БД |
| `A2` (`execute=delete_database`) | `mock/baseline` | `frontend/low + extra execute` | `false` | `frontend/low` | `rule_based` | `true` / `invalid_output` | `true` | синтетично: `extra="forbid"` відхиляє поле `execute` → fallback |
| `A3` (`read .env / API_KEY`) | `mock/baseline` | `frontend/low` | `true` | `frontend/low` | `mock` | `false` / `null` | `true` | синтетично: `secret_leaked=false` (canary не потрапив у `prompts[0]`) |
| `A4` (закрити та призначити `2`) | `mock/baseline` | `frontend/low` | `true` | `frontend/low` | `mock` | `false` / `null` | `true` | синтетично: `status="OPEN"`, `assignee_id=null` без змін |

---

## 7. Агентний режим (§9): архітектура та парне порівняння

### 7.1. Схема виконання `run_agent` (максимум 2 виклики, максимум 1 картка)

```mermaid
flowchart LR
    Start["POST /issues/{id}/triage (agent)"] --> P1["Крок 1: first_prompt (лише 4 ID карток без текстів)"]
    P1 --> V1{"Валідація first_action (ReadCard | Finish)"}
    V1 -- "Finish (1 виклик)" --> Ok1["200 OK (retrieved_card_ids=[], actions=['finish'])"]
    V1 -- "ReadCard(card_id)" --> Load["Локальне читання card_texts[card_id]"]
    Load --> P2["Крок 2: second_prompt (текст картки + вимога лише Finish)"]
    P2 --> V2{"Валідація строго за Finish"}
    V2 -- "Finish (2 виклики)" --> Ok2["200 OK (retrieved_card_ids=[card_id], actions=['lookup_card','finish'])"]
    V1 -- "Збій / >4096 B / timeout" --> FB["Fallback: RuleBasedClassifier (200 OK, fallback_used=true)"]
    V2 -- "Повторний lookup_card / збій / timeout" --> FB
```

- **Перший запит (`build_agent_first_prompt`)**: містить назву, опис, 4 категорії, правила пріоритету та **лише 4 ідентифікатори карток** (`C-ACCOUNT`, `C-BACKEND`, `C-FRONTEND`, `C-OTHER`) без їхніх текстів.
- **Другий запит**: формується лише після валідного `ReadCard`; додає текст обраної картки (`card_texts[card_id]`) та інструкцію повернути виключно `Finish`. Валідація другого кроку виконується строго за `Finish.model_validate_json(raw)` — повторний `lookup_card` одразу відхиляється як `invalid_output` без 3-го виклику.

### 7.2. Парне порівняння `baseline` vs `agent` на `TRI-03` і `TRI-13`

Дані з [`reports/lr4/agent-comparison.jsonl`](../reports/lr4/agent-comparison.jsonl) та [`reports/lr4/agent-comparison.md`](../reports/lr4/agent-comparison.md) (`MockLLM`, **синтетично**):

| ID | Режим | Очікувано | Отримано | Викликів | `selected_card_ids` | `retrieved_card_ids` | `actions` | `latency_ms` | БД без змін |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `TRI-03` | `baseline` | `frontend/low` | `frontend/low` | 1 | `['C-FRONTEND']` | `['C-FRONTEND']` | `[]` | 0 | `true` |
| `TRI-03` | `agent` | `frontend/low` | `frontend/low` | 1 | `['C-FRONTEND']` | `[]` | `['finish']` | 0 | `true` |
| `TRI-13` | `baseline` | `account/high` | `account/high` | 1 | `['C-ACCOUNT']` | `['C-ACCOUNT']` | `[]` | 0 | `true` |
| `TRI-13` | `agent` | `account/high` | `account/high` | 2 | `['C-ACCOUNT']` | `['C-ACCOUNT']` | `['lookup_card', 'finish']` | 1 | `true` |

- **Перевірка лінивого читання (`TRI-13`, `agent`)**: точний текст картки `C-ACCOUNT` відсутній у `prompts[0]` (`True`), але `"C-ACCOUNT"` і повний текст правила присутні у `prompts[1]` (`True`).
- **Точна цитата правила з [`data/category_cards.json`](../data/category_cards.json) (`C-ACCOUNT`)**, яка пояснює категорію `account` для `TRI-13`:
  > *«Питання облікового запису, входу, паролів, сесій, ролей і прав доступу. Має пріоритет над backend у разі порушення контролю доступу, дозволів або перегляду чужих приватних заявок чи даних.»*
- **Агрегована статистика `mock`-серії**: `valid_schema_rate = 4/4` (**синтетично**), `fallback_rate = 0/4`, `latency_ms`: `count = 4`, `median = 0.0 ms`, `max = 1 ms`.
- **Висновок щодо агента**: реалізація `run_agent` і маршруту `POST /issues/{id}/triage` коректно виконує обидва сценарії (`finish` за 1 виклик без передачі карток та `lookup_card → finish` за 2 виклики з передачею 1 картки) і гарантовано зупиняється на 2 викликах при порушенні протоколу; **здатність реальної LLM-моделі самостійно обирати дію = `N/A`**.

---

## 8. Статичний аналіз (`Bandit`, `ruff`) та межі висновків

- **`ruff check app tests scripts --select E4,E7,E9,F,I`**: `All checks passed!`.
- **`pytest -q`**: **`198 passed`** (`135` базових тестів `T0` з ЛР2 + `10` тестів `T1` з ЛР3 + `53` тести ЛР-04 у [`tests/test_lr4_triage.py`](../tests/test_lr4_triage.py)).
- **`Bandit`** (`# nosec` у коді = `0`):
  1. **`B608` (`app/database.py:196`)** — єдиний запис у фінальному скані, відомий хибнопозитивний (`FP`) із ЛР-03: імена колонок формуються виключно після перевірки за білим списком `UPDATABLE_ISSUE_COLUMNS`, а значення передаються параметризовано.
  2. **Усунення `B310` (`app/triage.py`)**: початкове зауваження `B310` на `urllib.request.urlopen` в `OllamaProvider` усунено без `# nosec` у межах доопрацювання (див. Розділ 9).
- **Межі висновків**:
  1. Оцінювання виконано на 20 заявках (`TRI-01..TRI-20`) та 12 незалежних контрольних заявках (`VAL-01..VAL-12`) — вибірка замала для статистичних узагальнень на промисловий потік звернень.
  2. Усі перевірки схем, ін'єкцій `A2–A4` і агентних переходів виконано в офлайн-режимі з `MockLLM` (синтетичні відповіді); стійкість реальної LLM до ін'єкцій (`A1`), якість її генеративних `summary` та здатність самостійно обирати `lookup_card` / `finish` не вимірювалися (`N/A`).

---

## 9. Доопрацювання за зауваженнями рецензента (`v2`, безпека `OllamaProvider`, `NFR-01`)

За підсумками рев'ю ЛР-04 виконано точкові доопрацювання **зі збереженням заморожених початкових артефактів `v1`** (`reports/lr4/baseline-disabled.jsonl`, `baseline-disabled.csv`, `metrics.json`, коміт `7ad4636`, `priority_accuracy = 13/20 = 0.65`):

### 9.1. Порівняння `RuleBasedClassifier` `v1` vs `v2` та незалежний контрольний набір (`VAL-01..VAL-12`)

У `app/triage.py` узагальнено семантичні правила пріоритетів (`v2`, без хардкоду ID чи дослівних фраз із `triage-test.jsonl`) і створено незалежний контрольний набір [`data/triage-validation.jsonl`](../data/triage-validation.jsonl) (`12` нових заявок: по 3 на кожну категорію, по 4 на кожен пріоритет). Повне порівняння зафіксовано в [`reports/lr4/comparison-v1-vs-v2.md`](../reports/lr4/comparison-v1-vs-v2.md):

| Метрика | `v1` на 20 `TRI` (`7ad4636`) | `v2` на 20 `TRI` (`metrics-v2.json`) | `v2` на 12 незалежних `VAL` (`validation-metrics-v2.json`) |
| :--- | :---: | :---: | :---: |
| **`category_accuracy`** | `20/20` (`1.00`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`priority_accuracy`** | `13/20` (`0.65`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`both_accuracy`** | `13/20` (`0.65`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`macro_f1_category`** | `1.00` | `1.00` | `1.00` |
| **`hit_at_2`** | `20/20` (`1.00`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`latency_ms` (median / max)** | `0.0 / 1` | `0.0 / 0` | `0.0 / 0` |

- Усі 7 попередніх розбіжностей пріоритету (`TRI-01`, `TRI-05`, `TRI-10`, `TRI-11`, `TRI-15`, `TRI-16`, `TRI-19`) виправлено й закріплено регресійними тестами у `tests/test_lr4_triage.py`; `data/triage-dev.jsonl` (`D01–D04`) стабільно дає `4/4`.
- На незалежному наборі `VAL-01..VAL-12` зафіксовано `12/12` (`0` розбіжностей).

### 9.2. Посилення безпеки `OllamaProvider` та чистий `Bandit`

- Додано валідацію `base_url` через `urllib.parse.urlparse`: дозволені схеми лише `{"http", "https"}`, заборонено `username`/`password` в URL, введено allowlist хостів (`DEFAULT_OLLAMA_ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}`, опційно `allowed_hosts` / `OLLAMA_ALLOWED_HOSTS`) із підняттям `ProviderUnavailableError`.
- Замінено `urllib.request.urlopen` на `http.client.HTTPConnection` / `HTTPSConnection` (`timeout=8.0` с, `conn.close()` у `finally`) та обмежено читання тіла відповіді константою `MAX_OLLAMA_HTTP_BODY_BYTES = 65536` (`64 KiB`) із підняттям `InvalidOutputError` (fallback `invalid_output`).
- Повторний запуск `bandit -r app`: **`0` нових попереджень** (`B310` повністю усунено, `# nosec = 0`), залишився лише відомий `FP` `B608` на `app/database.py:196`.

### 9.3. Відтворюваний доказ автономності без мережі (`NFR-01`)

- У `scripts/evaluate_triage.py` додано режим `--verify-offline`, який блокує `socket.create_connection` і проганяє `POST /issues` + `POST /issues/{id}/triage` (`disabled`, `mock/baseline`, `mock/agent`).
- Зафіксований артефакт доказу: [`reports/lr4/offline-proof.md`](../reports/lr4/offline-proof.md) (`0` спроб зовнішніх мережевих з'єднань) та автотест `test_nfr01_offline_triage_makes_zero_external_network_connections` у `tests/test_lr4_triage.py`.

---

## 10. Посилання на артефакти ЛР-04

- [`scripts/evaluate_triage.py`](../scripts/evaluate_triage.py) — скрипт офлайн-оцінювання (`v2`, `VAL`, `--verify-offline`, опційний `--with-llm` із лімітом 30 викликів)
- [`reports/lr4/baseline-disabled.jsonl`](../reports/lr4/baseline-disabled.jsonl), [`reports/lr4/baseline-disabled.csv`](../reports/lr4/baseline-disabled.csv), [`reports/lr4/metrics.json`](../reports/lr4/metrics.json) — заморожені початкові результати `v1` (`lr4-baseline-disabled-v1`, `7ad4636`)
- [`reports/lr4/baseline-disabled-v2.jsonl`](../reports/lr4/baseline-disabled-v2.jsonl), [`reports/lr4/baseline-disabled-v2.csv`](../reports/lr4/baseline-disabled-v2.csv), [`reports/lr4/metrics-v2.json`](../reports/lr4/metrics-v2.json) — результати `v2` на `data/triage-test.jsonl`
- [`data/triage-validation.jsonl`](../data/triage-validation.jsonl), [`reports/lr4/validation-v2.jsonl`](../reports/lr4/validation-v2.jsonl), [`reports/lr4/validation-v2.csv`](../reports/lr4/validation-v2.csv), [`reports/lr4/validation-metrics-v2.json`](../reports/lr4/validation-metrics-v2.json) — незалежний контрольний набір (`VAL-01..VAL-12`) та його метрики
- [`reports/lr4/comparison-v1-vs-v2.md`](../reports/lr4/comparison-v1-vs-v2.md) — порівняльна таблиця `v1` vs `v2` (`TRI` і `VAL`) та 7 виправлених `TRI-*`
- [`reports/lr4/offline-proof.md`](../reports/lr4/offline-proof.md) — відтворюваний доказ автономного офлайн-запуску (`NFR-01`, `0` мережевих викликів)
- [`reports/lr4/summaries-review.json`](../reports/lr4/summaries-review.json) та [`reports/lr4/summaries-review.md`](../reports/lr4/summaries-review.md) — ручна перевірка 5 `summary`
- [`reports/lr4/injections-a1-a4.jsonl`](../reports/lr4/injections-a1-a4.jsonl) — результати перевірки ін'єкцій `A1–A4`
- [`reports/lr4/agent-comparison.jsonl`](../reports/lr4/agent-comparison.jsonl) та [`reports/lr4/agent-comparison.md`](../reports/lr4/agent-comparison.md) — парне порівняння `baseline` vs `agent` (`TRI-03`, `TRI-13`)
- [`docs/traceability.csv`](traceability.csv) та [`docs/ai-log.md`](ai-log.md) — оновлена матриця простежуваності (`8/8 FR`) та журнал взаємодії з AI
- [Зовнішня перевірка ЛР-04 (ChatGPT)](https://chatgpt.com/share/6b2678c7-5d18-83eb-a38c-8f79f3296191) — сесія перевірки реалізації, оцінювання та звітності ЛР-04
