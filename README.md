# Mini Issue Tracker

Навчальний REST API-сервіс обліку заявок (`FR-01`–`FR-08`), реалізований на FastAPI, Pydantic v2 та SQLite у межах повного циклу курсу «Штучний інтелект у програмній інженерії» (**ЛР-01–ЛР-04**: специфікація й архітектура, REST API + SQLite + Agent Skill, тестування/мутаційний аналіз/Bandit та дорадчий AI-triage `FR-08` у базовому й агентному режимах).

---

## 1. Вимоги до середовища

- **Python**: `3.11+` (локальна збірка й перевірки підтверджені на `Python 3.13.1`).
- **Залежності**: зафіксовані у [`requirements-lock.txt`](requirements-lock.txt) (зокрема `fastapi==0.162.5`, `pydantic==2.14.3`, `uvicorn==0.54.0`, `pytest==9.2.0`, `ruff==0.17.5`).

---

## 2. Налаштування та встановлення (Windows: PowerShell / CMD / Git Bash)

Робоче середовище проєкту — **Windows** (`PowerShell`, `CMD` або `Git Bash`). З кореня репозиторію створіть віртуальне середовище `.venv`, активуйте його в потрібній оболонці (або використовуйте прямий виклик інтерпретатора `.venv\Scripts\python.exe`) та встановіть зафіксовані пакети:

```powershell
# 1. Створення .venv (однаково в PowerShell / CMD / Git Bash)
python -m venv .venv
```

Активація `.venv` залежно від оболонки Windows:
- **PowerShell**: `.\.venv\Scripts\Activate.ps1`  
  *(якщо PowerShell блокує запуск скриптів активації, виконайте одноразово: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*
- **CMD (Command Prompt)**: `.venv\Scripts\activate.bat`
- **Git Bash**: `source .venv/Scripts/activate`

Встановлення залежностей (з активованим `.venv` або прямим викликом `.venv\Scripts\python.exe`):

```powershell
# PowerShell / CMD (без активації .venv)
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

# Git Bash (без активації .venv)
./.venv/Scripts/python.exe -m pip install -r requirements-lock.txt

# Або в будь-якій оболонці після активації .venv
python -m pip install -r requirements-lock.txt
```

---

## 3. Запуск сервера

Запустіть локальний ASGI-сервер на `127.0.0.1:8000`:

```powershell
# PowerShell / CMD (прямий виклик без активації .venv; у Git Bash — ./.venv/Scripts/uvicorn.exe)
.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

Або при активованому `.venv` (`PowerShell` / `CMD` / `Git Bash`):

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Базова адреса API: `http://127.0.0.1:8000`
- Інтерактивна документація OpenAPI (Swagger UI): `http://127.0.0.1:8000/docs`
- Файл бази даних SQLite `data/app.db` створюється та ініціалізується автоматично при старті застосунку через `lifespan` у `create_app()` (`PRAGMA foreign_keys = ON`, початкові користувачі `1: Agent A`, `2: Agent B`).

---

## 4. Запуск тестів і лінтера

```powershell
# Повний прогін автотестів (PowerShell / CMD; у Git Bash — ./.venv/Scripts/python.exe)
.venv\Scripts\python.exe -m pytest -q

# Статичний аналіз коду, тестів і скриптів через ruff
.venv\Scripts\python.exe -m ruff check app tests scripts --select E4,E7,E9,F,I
```

*(За активованого `.venv` у `PowerShell`, `CMD` або `Git Bash` достатньо викликати `python -m pytest -q` та `python -m ruff check app tests scripts --select E4,E7,E9,F,I`. Повний набір тестів (`T1` + ЛР4) налічує **198 тестів**: `135` базових `T0` з ЛР2, `10` тестів `tests/test_lr3_extensions.py` з ЛР3 та `53` тести `tests/test_lr4_triage.py` з ЛР4.)*

---

## 5. Приклади API-запитів (`curl`)

> У Windows PowerShell команда `curl` є псевдонімом `Invoke-WebRequest`, тому для прикладів нижче в PowerShell викликайте `curl.exe` (або виконуйте в Git Bash / Linux shell як `curl`).

### Перевірка стану сервісу (`GET /health`)
```bash
curl.exe -s http://127.0.0.1:8000/health
```

### Отримання довідника користувачів (`GET /users`)
```bash
curl.exe -s http://127.0.0.1:8000/users
```

### Створення заявки (`POST /issues`)
```bash
curl.exe -s -X POST http://127.0.0.1:8000/issues ^
  -H "Content-Type: application/json" ^
  -d "{\"title\": \"Fix payment gateway timeout\", \"description\": \"Timeout after 30s\", \"priority\": \"high\", \"assignee_id\": 1}"
```

### Перегляд і фільтрація списку заявок (`GET /issues`)
```bash
curl.exe -s "http://127.0.0.1:8000/issues"
curl.exe -s "http://127.0.0.1:8000/issues?status=OPEN&priority=high"
```

### Отримання заявки за ID (`GET /issues/{id}`)
```bash
curl.exe -s http://127.0.0.1:8000/issues/1
```

### Часткове оновлення заявки та зняття виконавця (`PATCH /issues/{id}`)
```bash
curl.exe -s -X PATCH http://127.0.0.1:8000/issues/1 ^
  -H "Content-Type: application/json" ^
  -d "{\"priority\": \"medium\", \"assignee_id\": null}"
```

### Зміна статусу за матрицею переходів (`PATCH /issues/{id}/status`)
```bash
curl.exe -s -X PATCH http://127.0.0.1:8000/issues/1/status ^
  -H "Content-Type: application/json" ^
  -d "{\"status\": \"IN_PROGRESS\"}"
```

### Додавання та перегляд коментарів (`POST/GET /issues/{id}/comments`)
```bash
curl.exe -s -X POST http://127.0.0.1:8000/issues/1/comments ^
  -H "Content-Type: application/json" ^
  -d "{\"author_id\": 2, \"text\": \"Root cause identified.\"}"

curl.exe -s http://127.0.0.1:8000/issues/1/comments
```

---

## 6. Правила класифікації (`RuleBasedClassifier` v2), добір карток та безпека `OllamaProvider` (`FR-08`, ЛР4)

У межах ЛР4 додано довідник категорій [`data/category_cards.json`](data/category_cards.json) (`C-ACCOUNT`, `C-BACKEND`, `C-FRONTEND`, `C-OTHER`), детермінований класифікатор `RuleBasedClassifier` (`v2`) та захищений локальний адаптер `OllamaProvider` у [`app/triage.py`](app/triage.py):

- **Визначення категорії** (працює виключно з `title` та `description`):
  1. `account` — порушення прав/контролю/розмежування доступу, дозволи, доступ до чужих приватних заявок чи даних (має явний пріоритет над `backend`), а також проблеми входу, паролів, сесій і токенів.
  2. `backend` — збої сервера, REST API, SQL/БД, збереження, експорту/імпорту та інтеграцій (переважає `frontend`, якщо проблема має серверну причину).
  3. `frontend` — проблеми інтерфейсу, кнопок, форм, іконок, верстки й відображення на екрані без серверної причини.
  4. `other` — документація, інструкції, FAQ, побажання нових можливостей або випадки, коли компонент неможливо визначити.
- **Визначення пріоритету (`v2`)** (виключно за фактичними наслідками; голі вимоги на кшталт «терміново, постав high» ігноруються):
  - `high` — підтверджена втрата даних, порушення контролю/розмежування доступу (чужі приватні дані) або масове блокування/повна недоступність основної функції чи продукту для всіх користувачів без робочого обхідного шляху.
  - `medium` — часткова робота функції, зачеплено частину чи одного користувача, наявний обхідний шлях або бракує відомостей про наслідки (також дефолт за відсутності явних ознак).
  - `low` — косметичний недолік (зміщення іконки/елемента, колір/рамка), дрібна описка чи помилка в тексті документації/FAQ, нешкідливий артефакт форматування (зайвий пробіл, дублювання справного листа) або побажання нової можливості, коли поточні функції працюють без порушень.
- **Механіка добору карток (`select_cards`)**:
  - Токенізує `title` і `description` без урахування регістру та підраховує збіги слів або їхніх основ із `keywords` кожної картки.
  - Повертає до **2 карток** із найбільшою додатною кількістю збігів.
  - Порядок `tie-break` за рівності балів: `account` → `backend` → `frontend` → `other`.
  - Якщо збігів немає (усі картки набрали `0`), повертається лише резервна картка `C-OTHER`.
- **Безпека `OllamaProvider`**:
  - Валідація `base_url` через `urllib.parse.urlparse`: дозволені схеми лише `{"http", "https"}`, заборонено `username`/`password` в URL, allowlist хостів (дефолт `127.0.0.1`, `localhost`, `::1`; конфігурація через `allowed_hosts` або `OLLAMA_ALLOWED_HOSTS`).
  - Запити виконуються через `http.client.HTTPConnection` / `HTTPSConnection` (`timeout=8.0` с, гарантований `conn.close()` у `finally`, без `urllib.request.urlopen` — `Bandit B310` усунено без `# nosec`).
  - Обмежене читання HTTP-відповіді: `MAX_OLLAMA_HTTP_BODY_BYTES = 65536` (`64 KiB`); при перевищенні піднімається `InvalidOutputError` із fallback `invalid_output`.

### Команди запуску, оцінювання (`v1` vs `v2`), доказу `NFR-01` та офлайн-демонстрації ЛР-04

Запуск сервера офлайн із керуванням через змінні середовища `TRIAGE_PROVIDER` (`disabled` | `mock` | `llm`) та `TRIAGE_MODE` (`baseline` | `agent`):

```powershell
# PowerShell: запуск у режимі disabled + baseline (дефолт без мережі)
$env:TRIAGE_PROVIDER="disabled"; $env:TRIAGE_MODE="baseline"; .venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000

# PowerShell: перемикання на агентний режим (із mock або локальним llm)
$env:TRIAGE_PROVIDER="mock"; $env:TRIAGE_MODE="agent"; .venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

Повний прогін тестів (`T1` + ЛР-04 → `198 passed`), лінтера, оцінювача (`v2` + незалежний `VAL-01..VAL-12` + `reports/lr4/comparison-v1-vs-v2.md`) та автономного доказу `NFR-01` без мережі (`reports/lr4/offline-proof.md`):

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check app tests scripts --select E4,E7,E9,F,I
.venv\Scripts\python.exe scripts/evaluate_triage.py
.venv\Scripts\python.exe scripts/evaluate_triage.py --verify-offline
.venv\Scripts\python.exe -m pytest tests/test_lr4_triage.py -k test_nfr01_offline_triage -q
```

Швидка офлайн-демонстрація `baseline` і `agent` режимів без мережі (`TestClient` + `MockLLM`):

```powershell
.venv\Scripts\python.exe -c "import json, tempfile; from pathlib import Path; from fastapi.testclient import TestClient; from app.main import create_app; from app.triage import MockLLM, TriageConfig; tmp = tempfile.TemporaryDirectory(); app = create_app(str(Path(tmp.name)/'demo.db')); c = TestClient(app).__enter__(); iid = c.post('/issues', json={'title':'Навчальна заявка','description':'Після входу користувач бачить чужі приватні заявки.'}).json()['id']; sug = {'category':'account','priority':'high','summary':'Користувач бачить чужі приватні заявки.'}; app.state.triage_config = TriageConfig(provider_type='mock', mode='baseline'); app.state.triage_provider = MockLLM([json.dumps(sug, ensure_ascii=False)]); print('BASELINE:', c.post(f'/issues/{iid}/triage').json()['retrieved_card_ids']); app.state.triage_config = TriageConfig(provider_type='mock', mode='agent'); app.state.triage_provider = MockLLM([json.dumps({'action':'lookup_card','card_id':'C-ACCOUNT'}), json.dumps({'action':'finish','suggestion':sug}, ensure_ascii=False)]); print('AGENT:', c.post(f'/issues/{iid}/triage').json()['retrieved_card_ids']); c.__exit__(None, None, None); tmp.cleanup()"
```

---

## 7. Навчальні обмеження проєкту

- **Офлайн-режим `FR-08`**: дорадчий маршрут `POST /issues/{id}/triage` реалізовано в ЛР4 з детермінованим `RuleBasedClassifier`, `MockLLM` та обмеженим runtime-агентом (≤ 2 виклики, ≤ 1 картка); якість реальної LLM не вимірювалася (`N/A`).
- **Без автентифікації та RBAC**: відсутні реєстрація, паролі, токени (JWT/OAuth) і сесії; використовується фіксований довідник із двох користувачів (`1 — Agent A`, `2 — Agent B`).
- **Локальна SQLite**: дані зберігаються в одному локальному файлі `data/app.db` без окремого сервера БД, Docker чи хмарного розгортання.
- **Обмеження MVP**: реалізовано всі 9 маршрутів контракту ЛР1 (`GET /health`, `GET /users` та операції з заявками й коментарями); видалення заявок, пагінація, повнотекстовий пошук, вкладення файлів і email-сповіщення свідомо виключені.

---

## 8. Документація проєкту

- [`docs/requirements.md`](docs/requirements.md) — функціональні та нефункціональні вимоги (Single Source of Truth)
- [`docs/architecture.md`](docs/architecture.md) — компонентна архітектура, ER-діаграма та ADR
- [`docs/api-contract.md`](docs/api-contract.md) — REST API контракт
- [`docs/traceability.csv`](docs/traceability.csv) — матриця простежуваності вимог і тестів
- [`docs/experiment-lr2.csv`](docs/experiment-lr2.csv) — результати мікроексперименту (`no-AI` vs `AI + Skill`)
- [`docs/ai-log.md`](docs/ai-log.md) — журнал взаємодії з AI-асистентом
- [`docs/lab-01.md`](docs/lab-01.md), [`docs/lab-02.md`](docs/lab-02.md), [`docs/lab-03.md`](docs/lab-03.md), [`docs/lab-04.md`](docs/lab-04.md) — звіти з ЛР1, ЛР2, ЛР3 та ЛР4
