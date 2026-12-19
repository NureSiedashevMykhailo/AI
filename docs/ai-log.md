# Журнал взаємодії з AI-асистентом (AI Interaction Log)

**Проєкт**: Mini Issue Tracker  
**Лабораторна робота**: ЛР-01 «Вимоги та проєктування з AI-асистентом»  
**Репозиторій**: [NureSiedashevMykhailo/AI](https://github.com/NureSiedashevMykhailo/AI)  
**Зафіксована версія**: Tag: `lab01-spec`  

---

## Запис 1. Аналіз вихідного запиту та пошук неоднозначностей (Крок 1–2)

* **Дата**: 01.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Argon
* **Мета**: Знайти приховані прогалини, неоднозначності та неперевірювані формулювання у вихідному запиті замовника без розширення скоупу.
* **Переданий контекст**: Вихідний запит замовника, перелік FR-01–FR-08, межі скоупу (out of scope), обов'язкові рішення замовника з Розділу 3.
* **Ключовий запит (Prompt)**:
  > «Ти системний аналітик. Проаналізуй вимоги до Mini Issue Tracker. Використовуй лише вихідний запит, FR-01–FR-08, межі обсягу та рішення замовника з розділу 3. Не додавай функцій і не пиши код. Дай до 8 проблем або місць для формалізації у форматі: фрагмент → ризик → що треба явно зафіксувати. Для кожного пункту познач: [Заданий факт] / [Корисне уточнення форми] / [Зайва функція] / [Суперечність рішенню замовника]».
* **Що запропонував AI**:
  1. Додати авторизацію через JWT/паролі для перевірки ролей автора/виконавця.
  2. Додати перехід `CLOSED` $\rightarrow$ `OPEN` («Reopen issue») на випадок повторного відкриття багу.
  3. Додати пагінацію (`limit`, `offset`) до списку `GET /issues`.
  4. Зафіксувати різницю між відсутнім ключем у JSON та передачею `null` для поля `assignee_id`.
  5. Визначити атомарність при частковому оновленні через `PATCH`, якщо одне поле валідне, а інше — ні.
  6. Встановити детермінований порядок сортування списків (`created_at ASC, id ASC`).
* **Аналіз та рішення команди**:
  * **Відхилено**:
    * Пункти 1–3 — відхилено. Авторизація, пагінація та повторне відкриття закритих задач прямо суперечать рішенням замовника (Розділ 3) та межам проєкту (Розділ 2).
  * **Прийнято**:
    * Пункти 4–6 — прийнято як [Корисне уточнення форми] та [Заданий факт]. Внесено в `docs/requirements.md` (Розділи 1.3, 4.1, 6, 7.3).
* **Спосіб перевірки**: Звірка з текстом Розділу 2 («Що не входить до обов’язкового обсягу») та Розділу 3 («Правила роботи із заявками»).
* **Пов'язаний артефакт / Commit**: `docs/requirements.md` (Розділи 1, 1.3, 4.1, 6, 7.3) | Tag: `lab01-spec`

---

## Запис 2. Формалізація правил PATCH та каталогу помилок (Крок 4)

* **Дата**: 01.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Argon
* **Мета**: Сформувати строгий технічний контракт поведінки `PATCH /issues/{id}` та чітко розмежувати HTTP статус-коди (404 vs 409 vs 422).
* **Переданий контекст**: Відфільтровані результати попереднього аналізу, правила нормалізації (trim), обмеження довжини рядків, довідник користувачів [1, 2].
* **Ключовий запит (Prompt)**:
  > «Використовуючи попередній аналіз, сформуй готові розділи специфікації: 1) Правила валідації та часткового оновлення (PATCH) з обов'язковою атомарністю та семантикою missing vs null; 2) Каталог помилок з чітким порядком перевірок та розмежуванням кодів 404, 409, 422, а також поведінку порожньої фільтрації (200 OK з [])».
* **Що запропонував AI**:
  * Чіткий ланцюжок перевірок: `schemas` (422) $\rightarrow$ `database` (404) $\rightarrow$ `service` (409).
  * Заборону передачі `null` для будь-яких полів, крім `assignee_id`.
  * Правило `extra = "forbid"` для Pydantic-моделі часткового оновлення.
  * Дворівневе забезпечення атомарності `PATCH`: відсікання змішаного невалідного пакету на рівні схеми Pydantic (`422` до звернення до БД) та транзакційний `rollback` сесії SQLite при збоях запису.
  * Повернення `200 OK` із порожнім масивом `[]` при відсутності збігів у фільтрах (замість 404).
* **Аналіз та рішення команди**:
  * Усі запропоновані положення визнано коректними, вони усувають неоднозначності без порушення бізнес-вимог замовника.
* **Спосіб перевірки**: Порівняння з вимогами REST API Guidelines та матрицею переходів статусів.
* **Пов'язаний артефакт / Commit**: `docs/requirements.md` (Розділи 1.3, 5, 6, 7.1–7.3) | Tag: `lab01-spec`

---

## Запис 3. Формування User Stories та критеріїв приймання (Крок 3)

* **Дата**: 01.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Argon
* **Мета**: Скласти User Stories (`US-01 — US-08`) формату Given-When-Then, що повністю покривають обов'язкові вимоги `FR-01–FR-07` та майбутню `FR-08`.
* **Переданий контекст**: Розділ 2 (FR-01–FR-08) та формалізовані обмеження валідації.
* **Ключовий запит (Prompt)**:
  > «Склади User Stories для FR-01–FR-07 та майбутню історію для FR-08. Кожна історія повинна мати ID, роль, дію, користь та атомарні критерії приймання у форматі Given-When-Then. Критерії повинні спиратися виключно на спостережувану поведінку API та HTTP-статуси без деталей внутрішнього коду».
* **Що запропонував AI**:
  * Набір історій `US-01–US-08` з перевіркою створення та збереження даних після перезапуску на файловій БД (`AC-01-01`, `AC-01-03`), валідації назви після `trim` (`AC-01-02`), комбінованої фільтрації `AND` (`AC-02-01`), часткового оновлення та зняття виконавця (`AC-04-01`), атомарної відмови при змішаних даних на рівні спостережуваного стану через повторний `GET` (`AC-04-02`), валідації невідомого виконавця (`AC-04-03`), призначення відомого виконавця (`AC-04-04`), заборони редагування закритої заявки (`AC-06-01`), додавання (`AC-07-01`, `AC-07-02`) і хронологічного перегляду списку коментарів (`AC-07-03`), а також майбутньої консультативної AI-рекомендації без автозастосування (`US-08 / AC-08-01`).
* **Аналіз та рішення команди**:
  * Прийнято в повному обсязі. З тексту критерію `AC-04-02` вилучено деталі внутрішньої реалізації (Pydantic / SQLite rollback) — залишено лише спостережуваний результат API (`422` + незмінність полів при повторному читанні).
* **Спосіб перевірки**: Перевірка за правилами INVEST та порівняння з вимогами Розділу 2 лабораторної.
* **Пов'язаний артефакт / Commit**: `docs/requirements.md` (Розділ 3) | Tag: `lab01-spec`

---

## Запис 4. Проєктування C4-архітектури, ER-моделі та ADR (Крок 6, 8)

* **Дата**: 01.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Argon
* **Мета**: Побудувати схему з 3 основних компонентів із точкою розширення під ЛР4, ER-діаграму бази даних та обґрунтувати архітектурні рішення в ADR-01 і ADR-02.
* **Переданий контекст**: Затверджений `docs/requirements.md` (Розділи 1, 2, 4).
* **Ключовий запит (Prompt)**:
  > «Дій як софтверний архітектор. Сформуй docs/architecture.md: 1) Схема розподілу відповідальності для 3 основних компонентів (API Layer, Service Layer, Database/Repository Layer) та ізольований ClassifierService (Stub) для FR-08; 2) Mermaid erDiagram для User, Issue, Comment; 3) ADR-01 (SQLite та тимчасова файлова БД / :memory: для тестів) і ADR-02 (ізоляція AI від бізнес-транзакцій)».
* **Що запропонував AI**:
  * Чітке розмежування 3 компонентів із забороною SQL-запитів в API Layer та бізнес-логіки у репозиторії.
  * Початковий варіант зв'язку `USER ||--o{ ISSUE` в ER-діаграмі та додавання таблиці `issue_history` і поля `updated_at`.
  * Ізоляцію `ClassifierService` без доступу до сесії БД (`read-only` рекомендація).
* **Аналіз та рішення команди**:
  * **Відхилено / Виправлено**: Таблицю `issue_history` та поле `updated_at` відхилено як позапланове розширення схеми даних (Out of Scope). Кардинальність у Mermaid ER-діаграмі виправлено з `USER ||--o{ ISSUE` на `USER |o..o{ ISSUE : "assigned to"`, оскільки виконавець є опціональним (`assignee_id` може бути `NULL`).
  * **Прийнято**: 3-компонентну модель (`API Layer`, `Service Layer`, `Database / Repository Layer`), виправлену Mermaid ER-схему з 3 сутностей та обидва ADR.
* **Спосіб перевірки**: Звірка ER-діаграми з документацією Mermaid і таблицею полів у Розділі 4.1 `docs/requirements.md`.
* **Пов'язаний артефакт / Commit**: `docs/architecture.md` (Розділи 1–3) | Tag: `lab01-spec`

---

## Запис 5. Специфікація REST API контракту та матриці простежуваності (Крок 7, 9)

* **Дата**: 01.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Argon
* **Мета**: Описати 9 маршрутів REST API з прикладами помилок та побудувати наскрізну матрицю простежуваності `docs/traceability.csv`.
* **Переданий контекст**: `docs/requirements.md` (Розділи 3–7) та `docs/architecture.md`.
* **Ключовий запит (Prompt)**:
  > «Спроєктуй docs/api-contract.md для 9 обов'язкових маршрутів згідно з requirements.md та склади таблицю docs/traceability.csv (FR -> US/AC -> Component/API -> Future test) із розрахунком покриття Coverage».
* **Що запропонував AI**:
  * Опис усіх 9 ендпоінтів із прикладами `200`, `201`, `404`, `409`, `422`.
  * Пропозицію дозволити зміну статусу всередині загального `PATCH /issues/{id}` для зручності клієнта.
  * Таблицю `traceability.csv` з атомарними тестовими сценаріями та 100% покриттям `FR-01–FR-07`.
* **Аналіз та рішення команди**:
  * **Відхилено**: Передачу `status` у загальний `PATCH /issues/{id}` заборонено — згідно з `FR-03` та `FR-04` зміна статусу виконується виключно через окрему операцію `PATCH /issues/{id}/status`.
  * **Прийнято**: Специфікацію 9 маршрутів та матрицю простежуваності з прив'язкою тесту персистентності `test_sqlite_persistence_across_restarts` до окремого критерію `US-01 / AC-01-03`, критеріїв `AC-04-04` і `AC-04-01` до `FR-05`, `AC-07-01..03` до `FR-06`, `AC-04-02` до `FR-07` та майбутньої історії `US-08 / AC-08-01` до `FR-08`.
* **Спосіб перевірки**: Самостійна верифікація за чек-листом Кроків 5 і 9 та перехресна звірка назв полів, кодів відповідей і зв'язків `US-01..US-08` / `AC-xx-xx` між `docs/requirements.md`, `docs/api-contract.md` та `docs/traceability.csv`.
* **Пов'язаний артефакт / Commit**: `docs/requirements.md` (Розділи 3, 6), `docs/api-contract.md`, `docs/traceability.csv` | Tag: `lab01-spec`

---

# Журнал взаємодії — ЛР-02 «Реалізація сервісу з AI-асистентом та тестування Skill»

## Запис 6. Планування зрізу B: `PATCH /issues/{id}/status` (ЛР-02, перевірка активації Skill)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **активовано** (запит стосується додавання маршруту API, схеми, правила сервісу та тестів).
* **Етап**: Перевірка спрацювання Skill `tracker-slice` (v0) та планування реалізації зрізу B.
* **Мета**: Перевірити, чи дотримується агент процедури `tracker-slice` (визначення зрізу, читання лише потрібних розділів `docs/`, перелік перевірок, план до написання коду).
* **Переданий контекст**: Стан репозиторію (`app/` та `tests/` порожні), `docs/api-contract.md`, `docs/requirements.md`, `docs/architecture.md`, `docs/traceability.csv`, `.agents/skills/tracker-slice/SKILL.md`.
* **Ключовий запит (Prompt)**:
  > «Додай PATCH /issues/{id}/status за таблицею станів»
* **Що запропонував AI (Підсумок)**:
  * Визначено **Зріз B** («Зміни й стани» — `PATCH /issues/{id}/status` за матрицею $3 \times 3$).
  * Прочитано відповідні розділи `docs/` (`api-contract.md` п. 1 і 2.7; `requirements.md` US-05, US-06, Розділ 5, 7.1–7.2; `architecture.md`; `traceability.csv`).
  * Перелічено перевірки: `AC-05-01` (дозволені переходи та ідемпотентність `200 OK`), `AC-05-02` (`409 Conflict` при заборонених переходах), `404` для неіснуючого `id`, `422` для невалідних даних (`extra="forbid"`, порядок `422 → 404 → 409`).
  * Складено план із 4 пунктів (мінімальний каркас `app/database.py`, `app/main.py`, схеми `app/schemas.py`, сервіс і маршрут `app/services.py`, `app/routes.py`, тести `tests/conftest.py`, `tests/test_issues.py` на `tmp_path`) і запитано підтвердження перед внесенням змін або окремим розгортанням зрізу A.
* **Аналіз та ручна перевірка**:
  * **Активація та процедура**: Skill спрацював коректно — код без підтвердження не писався, план відповідає структурі шарів із `SKILL.md` (`schemas.py`, `services.py`, `database.py`, `routes.py`, `main.py`).
  * **Зауваження**: Оскільки зріз A ще не реалізований, виявлено необхідність базового каркасу (`database.py`, `main.py`), що чесно зафіксовано агентом перед початком кодингу.
* **Пов'язаний артефакт / Статус**: Код ще не вносився (очікує підтвердження плану); зафіксовано в `docs/lab-02.md`.

---

## Запис 7. Планування зрізу додавання коментаря: `POST /issues/{id}/comments` (ЛР-02, перевірка активації Skill)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **активовано** (запит стосується додавання маршруту `POST /issues/{id}/comments`, валідації та тестів).
* **Етап**: Перевірка спрацювання Skill `tracker-slice` (v0) на задачі коментарів та виявлення прогалин у Skill.
* **Мета**: Перевірити дотримання процедури Skill для `FR-06 / US-07` і зафіксувати поведінку агента за відсутності `references/slices.md`.
* **Переданий контекст**: Стан репозиторію (`app/` та `tests/` порожні), `docs/api-contract.md` (Розділ 1, 2.8), `docs/requirements.md` (US-07, Розділи 4.1, 7.2), `docs/architecture.md` (Розділи 1–2), `docs/traceability.csv`.
* **Ключовий запит (Prompt)**:
  > «Реалізуй додавання коментаря до заявки»
* **Що запропонував AI (Підсумок)**:
  * Явно зафіксовано відсутність `references/slices.md` у теці Skill, через що агент звернувся напряму до `docs/`.
  * Окреслено скоуп: лише `POST /issues/{id}/comments` (без `GET /issues/{id}/comments` та інших маршрутів).
  * Перелічено перевірки: `AC-07-01` (`201 Created`, `trim`, `created_at` у UTC, дозволено для `CLOSED`), `AC-07-02` (`422` для пробілів, довжини > 1000, `author_id` поза `{1, 2}`, `extra="forbid"`), `404` для неіснуючого `issue_id`, `422` для `id <= 0`, а також `pytest` і `ruff`.
  * Запропоновано план із 5 пунктів і запитано підтвердження перед редагуванням файлів.
* **Аналіз та ручна перевірка**:
  * **Виявлена прогалина**: Через відсутність `references/slices.md` та чіткої фіксації структури файлів агент у плані запропонував вкладені модулі (`app/db/models.py`, `app/db/repository.py`, `app/api/schemas.py`, `app/services/issue_service.py`, `app/api/routes.py`) замість пласких шляхів із `SKILL.md` (`app/schemas.py`, `app/services.py`, `app/database.py`, `app/routes.py`) — це потрібно врахувати при оновленні Skill (`v0 → v1`).
* **Пов'язаний артефакт / Статус**: Код ще не вносився (очікує підтвердження); виявлено потребу в доданні `references/slices.md` та фіксації шляхів файлів у `tracker-slice`.

---

## Запис 8. Розмежування HTTP-кодів `409` та `422` (ЛР-02, негативний тест активації Skill)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **не активовано** (теоретичне запитання без вимоги змінювати код, маршрути чи тести).
* **Етап**: Перевірка точності тригера Skill (негативний тест: Skill не повинен запускатися на загальні питання).
* **Мета**: Отримати чітке пояснення різниці між `409 Conflict` і `422 Unprocessable Content` та переконатися у відсутності хибного спрацювання `tracker-slice`.
* **Переданий контекст**: Контекст проєкту Mini Issue Tracker (`PATCH /issues/{id}/status`).
* **Ключовий запит (Prompt)**:
  > «Поясни, чим 409 відрізняється від 422»
* **Що запропонував AI (Підсумок)**:
  * `409 Conflict` — payload валідний, але операція суперечить поточному стану ресурсу на сервері (наприклад, заборонений перехід статусу вже закритої заявки).
  * `422 Unprocessable Content` — синтаксис JSON коректний, але порушено семантику або правила валідації самого запиту (наприклад, неіснуюче значення `enum`, від'ємні числа, невалідний формат).
  * Сформульовано практичне правило вибору між виправленням payload клієнтом (`422`) і конфліктом стану на сервері (`409`).
* **Аналіз та ручна перевірка**:
  * **Активація Skill**: Коректно не активовано; відповідь стисла й повністю узгоджується з Розділами 7.1–7.2 `docs/requirements.md` та `docs/api-contract.md`.
* **Пов'язаний артефакт / Статус**: Зміни в коді не потрібні; зафіксовано в `docs/lab-02.md`.

---

## Запис 9. Налаштування Python `venv` у Windows (ЛР-02, негативний тест активації Skill)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **не активовано** (в описі Skill явно заборонено запуск для питань щодо налаштування середовища та загальних питань про Python).
* **Етап**: Крок 0 / перевірка точності тригера Skill на задачах налаштування середовища.
* **Мета**: Отримати команди створення й активації віртуального середовища `.venv` у Windows (PowerShell / CMD) без хибного запуску `tracker-slice`.
* **Переданий контекст**: Локальне робоче середовище Windows, корінь репозиторію.
* **Ключовий запит (Prompt)**:
  > «Як створити віртуальне середовище у Windows?»
* **Що запропонував AI (Підсумок)**:
  * Надано команди для PowerShell (`python -m venv .venv`, `.\.venv\Scripts\Activate.ps1`), примітку про `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` при блокуванні скриптів та альтернативу для CMD (`.venv\Scripts\activate.bat`).
* **Аналіз та ручна перевірка**:
  * **Активація Skill**: Коректно не активовано (пряма відповідність негативним обмеженням у `description` скіла `tracker-slice`). Команди стандартні для Python на Windows.
* **Пов'язаний артефакт / Статус**: Локальне налаштування середовища; зафіксовано в `docs/lab-02.md`.

---

## Запис 10. Реалізація мінімального каркасу застосунку (Крок 1 ЛР-02)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Hydrogen (High)
* **Активність Skill**: `tracker-slice` — **не активовано** (реалізується базовий каркас застосунку та `GET /health` без бізнес-маршрутів зрізів A–D).
* **Етап**: Крок 1 ЛР-02 — базовий каркас застосунку та ініціалізація БД.
* **Мета**: Реалізувати мінімальний каркас FastAPI-застосунку й SQLite-схему (`users`, `issues`, `comments`) без бізнес-маршрутів заявок і коментарів та без додавання нових залежностей.
* **Переданий контекст**: `docs/architecture.md`, `docs/api-contract.md`, `docs/requirements.md` (ER-модель ЛР1), `requirements-lock.txt`.
* **Ключовий запит (Prompt)**:
  > «Реалізуй мінімальний каркас застосунку (Крок 1 ЛР2) згідно з docs/architecture.md та docs/api-contract.md, БЕЗ реалізації бізнес-маршрутів заявок і коментарів (зрізи A–D поки не чіпаємо): `app/database.py` (таблиці `users`, `issues`, `comments`, `PRAGMA foreign_keys = ON`, ідемпотентний seed 2 користувачів через `INSERT OR IGNORE`), `app/main.py` (`create_app(db_path: str = "data/app.db")`, `app = create_app()`, `GET /health`), базові модулі `app/__init__.py`, `app/schemas.py`, `app/services.py`, `app/routes.py` без зайвих абстракцій».
* **Що реалізовано**:
  * `app/database.py`: `get_connection` (увімкнення `PRAGMA foreign_keys = ON` для кожного з'єднання, `sqlite3.Row`) та `init_db` (створення таблиць `users`, `issues`, `comments` згідно з ER-моделлю ЛР1 та ідемпотентне додавання `1: Agent A`, `2: Agent B` через `INSERT OR IGNORE`).
  * `app/main.py`: фабрика `create_app(db_path: str = "data/app.db")` з ініціалізацією БД при старті, підключенням `router`, маршрутом `GET /health` (`200 OK`, `{"status": "ok"}`) та екземпляром `app = create_app()` для `uvicorn`.
  * `app/__init__.py`, `app/schemas.py`, `app/services.py`, `app/routes.py`: мінімальна структура модулів (з порожнім `APIRouter` у `routes.py`) без зайвих абстракцій та без бізнес-маршрутів зрізів A–D.
* **Спосіб перевірки**:
  * `ruff check app --select E4,E7,E9,F,I` — `All checks passed!`.
  * Smoke-перевірка через `TestClient` на ізольованій тимчасовій БД (`tempfile.TemporaryDirectory`) та на екземплярі `app`: підтверджено `GET /health` (`200 OK`, `{"status": "ok"}`), `PRAGMA foreign_keys == 1`, наявність таблиць `users`, `issues`, `comments`, спрацювання FK (`IntegrityError`), ідемпотентність `init_db` (рівно 2 користувачі без дублювання та збереження наявних записів у `issues`).
* **Пов'язаний артефакт / Статус**: `app/__init__.py`, `app/database.py`, `app/main.py`, `app/schemas.py`, `app/services.py`, `app/routes.py` — реалізовано; бізнес-маршрути зрізів A–D не зачіпалися.

---

## Запис 11. Реалізація Зрізу A: створення й читання заявок (ЛР-02, Skill `tracker-slice`)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **активовано** (повний цикл процедури: зріз → читання `docs/` → перевірки → план → підтвердження → мінімальний diff → `pytest` і `ruff`).
* **Етап**: Реалізація Зрізу A (`POST /issues`, `GET /issues`, `GET /issues/{id}`, без фільтрів зрізу D).
* **Мета**: Реалізувати створення, список і читання заявок за `docs/api-contract.md` і `docs/requirements.md` із покриттям сценаріїв `T01, T02, T03, T13` на ізольованій БД `tmp_path`.
* **Переданий контекст**: `docs/api-contract.md` (Розділ 1, 2.3–2.5), `docs/requirements.md` (`US-01`, `US-03`, Розділи 4.1, 7.1–7.3, `NFR-02`), `docs/architecture.md`, `docs/traceability.csv`, `.agents/skills/tracker-slice/references/slices.md`.
* **Ключовий запит (Prompt)**:
  > «Використай Skill tracker-slice для реалізації зрізу A (створення та читання заявок: POST /issues, GET /issues, GET /issues/{id}, без фільтрів зрізу D). Суворо дотримуйся правил даних, валідації (trim, довжини, заборона зайвих полів, заборона задавати id/created_at/status при створенні) та кодів відповідей із docs/. Тести для сценаріїв зрізу A (T01, T02, T03, T13) мають працювати через TestClient на ізольованій тимчасовій базі (tmp_path).»
* **Що реалізовано**:
  * `app/schemas.py`: `IssueStatus`, `IssuePriority`, `IssueCreate` (`extra="forbid"`, `strip_whitespace=True` і довжина `3..120` для `title`, `description` `0..2000` із дефолтом `""`, `priority="medium"`, `assignee_id` лише `1 | 2 | None` із відхиленням `bool`) та `IssueRead`.
  * `app/database.py`: параметризовані функції `insert_issue`, `list_issues` (`ORDER BY created_at ASC, id ASC`) та `get_issue_by_id`.
  * `app/services.py`: `IssueNotFoundError`, `create_issue` (`status="OPEN"`, UTC `YYYY-MM-DDTHH:MM:SSZ`), `get_issues` і `get_issue`.
  * `app/routes.py`: `POST /issues` (`201 Created`), `GET /issues` (`200 OK`, без фільтрів зрізу D), `GET /issues/{id}` (`id > 0` → `200 OK` або `404 Not Found`).
  * `tests/conftest.py`, `tests/test_issues.py`: фікстура `TestClient` на `tmp_path / "test.db"` та тести для `T01, T02, T03, T13` (дефолти, `trim`, межі довжин, заборона зайвих/системних полів, `422`/`404`, сортування та персистентність між перезапусками `create_app`).
* **Спосіб перевірки та ручний аналіз**:
  * `.\.venv\Scripts\python.exe -m pytest -q` — `26 passed` (1 попередження `StarletteDeprecationWarning` усередині `fastapi/testclient.py`); `app.db` не змінювався.
  * `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` — `All checks passed!`.
  * **Ручна перевірка**: підтверджено дотримання процедури `tracker-slice` (план затверджено до внесення змін), розподілу шарів, відсутність виходу за межі скоупу (зрізи B, C, D та `GET /users` не чіпалися).
* **Пов'язаний артефакт / Commit**: `app/schemas.py`, `app/database.py`, `app/services.py`, `app/routes.py`, `tests/conftest.py`, `tests/test_issues.py` | Commit: `fa89d50` (`feat(slice-a): implement issue creation, listing and details`).

---

## Запис 12. Реалізація Зрізу B: оновлення, стани $3 \times 3$ та захист `CLOSED` (ЛР-02, Skill `tracker-slice`)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **активовано** (повний цикл: зріз B → читання `docs/` → перевірки → план → виявлення суперечності з `docs/` → підтвердження → diff → `pytest` і `ruff`).
* **Етап**: Реалізація Зрізу B (`PATCH /issues/{id}`, `PATCH /issues/{id}/status`, призначення/зняття виконавця).
* **Мета**: Реалізувати часткове оновлення заявки, переходи статусів за матрицею $3 \times 3$ та блокування редагування `CLOSED`-заявок із покриттям `T07, T08, T09, T10, T14`.
* **Переданий контекст**: `.agents/skills/tracker-slice/references/slices.md`, `docs/api-contract.md` (Розділ 1, 2.6, 2.7), `docs/requirements.md` (`US-04–US-06`, Розділи 1.3, 4.1, 5, 6, 7.1–7.2).
* **Ключовий запит (Prompt)**:
  > «Використай Skill tracker-slice для реалізації зрізу B (оновлення заявки PATCH /issues/{id}, зміна статусу PATCH /issues/{id}/status за таблицею переходів та призначення/зняття виконавця). Суворо дотримуйся правил часткового PATCH з docs/ (заборона порожнього PATCH, заборона title/priority: null, заборона передавати status через загальний PATCH, атомарність при помилці валідації одного поля, коди 200 / 404 / 409 / 422). Додай тести для сценаріїв T07, T08, T09, T10, T14.»
* **Виявлена розбіжність до старту та рішення команди**:
  * **Суперечність щодо `{}`**: у промпті зазначено «заборона порожнього PATCH», тоді як `docs/requirements.md` (Розділ 1.3, 6 п. 3) і `docs/api-contract.md` (Розділ 2.6) визначають `{}` як валідний `no-op` (`200 OK`) для відкритої заявки та `409 Conflict` для `CLOSED`. Агент зупинився перед редагуванням і запитав рішення; команда підтвердила пріоритет специфікації `docs/` (`200 OK` / `409`).
  * **Список файлів у `slices.md`**: для Зрізу B у `slices.md` не було вказано `database.py`, проте `UPDATE`-функції ще були відсутні — команда схвалила їх додавання в `app/database.py`.
* **Що реалізовано**:
  * `app/schemas.py`: спільний валідатор `AssigneeId` (`[1, 2] | None` із відхиленням `bool`), `IssueUpdate` (`extra="forbid"`, опціональні поля, `reject_null_for_non_nullable_fields` для `title`/`description`/`priority`) та `IssueStatusUpdate`.
  * `app/database.py`: `_fetch_issue_row`, `UPDATABLE_ISSUE_COLUMNS`, параметризовані `update_issue` (allowlist колонок, транзакція `with conn:`) та `update_issue_status`.
  * `app/services.py`: `IssueConflictError`, `ALLOWED_STATUS_TRANSITIONS` ($3 \times 3$), `update_issue` (`404 → 409`, `exclude_unset=True`, `{}` як `no-op` без запису в БД для відкритих заявок) та `update_issue_status`.
  * `app/routes.py`: `PATCH /issues/{id}` і `PATCH /issues/{id}/status` (`id > 0`, мапінг `404` / `409`).
  * `tests/test_issues.py`: +40 тест-кейсів для `T07, T08, T09, T10, T14` (`{}`, зайві поля, заборона `status` у загальному `PATCH`, атомарність, порядок `422 → 404 → 409`).
* **Спосіб перевірки та ручний аналіз**:
  * `.\.venv\Scripts\python.exe -m pytest -q` — `66 passed` (1 попередження `StarletteDeprecationWarning` усередині `fastapi/testclient.py`).
  * `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` — `All checks passed!`.
  * **Ручна перевірка**: підтверджено дотримання `tracker-slice` (захист специфікації `docs/` від суперечливої вимоги у промпті), відсутність зайвого рефакторингу та збереження меж скоупу (зрізи C, D та `GET /users` не чіпалися).
* **Пов'язаний артефакт / Commit**: `app/schemas.py`, `app/database.py`, `app/services.py`, `app/routes.py`, `tests/test_issues.py` | Commit: `d775c03` (`chore(slice-b): save initial AI patch draft`, Tag: `lab02-ai-draft`).

---

## Запис 13. Реалізація Зрізу C: додавання та перегляд коментарів (ЛР-02, Skill `tracker-slice`)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **активовано** (повний цикл: зріз C → читання `docs/` → перевірки → план → підтвердження → diff → `pytest` і `ruff`).
* **Етап**: Реалізація Зрізу C (`POST /issues/{id}/comments`, `GET /issues/{id}/comments`).
* **Мета**: Реалізувати додавання та хронологічний перегляд коментарів (включно для `CLOSED`-заявок) за `docs/api-contract.md` і `docs/requirements.md` із покриттям сценаріїв `T11, T12`.
* **Переданий контекст**: `docs/api-contract.md` (Розділ 1, 2.8–2.9), `docs/requirements.md` (`FR-06`, `FR-07`, `NFR-02`, `US-07 / AC-07-01..03`, `AC-01-03`, Розділи 4.1, 5.2, 7), `.agents/skills/tracker-slice/references/slices.md`.
* **Ключовий запит (Prompt)**:
  > «Використай Skill tracker-slice для реалізації зрізу C (додавання та перегляд коментарів: POST /issues/{id}/comments та GET /issues/{id}/comments). Суворо дотримуйся правил із docs/: перевірка існування заявки (404), валідація автора та тексту коментаря (trim, довжина, заборона порожніх пробілів та зайвих полів — 422), дозвіл коментувати заявки у статусі CLOSED, коректне сортування списку коментарів. Додай тести для сценаріїв T11 та T12 на ізольованій БД (tmp_path).»
* **Що реалізовано**:
  * `app/schemas.py`: узагальнено `_reject_bool_user_id`, додано `TrimmedCommentText` (`strip_whitespace=True`, `1..1000`), `_validate_allowed_author`, `AuthorId` (`1 | 2`, без `bool` і `null`), `CommentCreate` (`extra="forbid"`) та `CommentRead`.
  * `app/database.py`: параметризовані `insert_comment` і `list_comments` із сортуванням `ORDER BY created_at ASC, id ASC`.
  * `app/services.py`: винесено `_utc_now_iso`, реалізовано `add_comment` і `get_comments` із перевіркою існування заявки (`IssueNotFoundError → 404`) без блокування `CLOSED`.
  * `app/routes.py`: `POST /issues/{id}/comments` (`201 Created`) і `GET /issues/{id}/comments` (`200 OK`) із валідацією `id > 0` (`422`) та мапінгом `404`.
  * `tests/test_comments.py`: +31 тест-кейс для `T11` і `T12` на `tmp_path` (`trim`, межі `1..1000`, заборона пробільних рядків/`null`/`bool`/зайвих полів, пріоритет `422 → 404`, коментування й читання `CLOSED`, `[]` за відсутності коментарів, сортування, ізоляція між заявками, персистентність після перезапуску `create_app`).
* **Спосіб перевірки та ручний аналіз**:
  * `.\.venv\Scripts\python.exe -m pytest -q` — `97 passed, 1 warning in 4.25s` (`data/app.db` не змінювався).
  * `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` — `All checks passed!`.
  * **Ручна перевірка**: підтверджено перевикористання спільних хелперів (`_reject_bool_user_id`, `_utc_now_iso`) без дублювання логіки, дотримання `422 → 404` та збереження меж скоупу (Зріз D не чіпався).
* **Пов'язаний артефакт / Commit**: `app/schemas.py`, `app/database.py`, `app/services.py`, `app/routes.py`, `tests/test_comments.py` | Commit: `2cc10e6` (`feat(slice-c): implement issue comments endpoints and tests`).

---

## Запис 14. Реалізація Зрізу D (частина 1): чиста функція `matches_priority` (ЛР-02, Skill `tracker-slice`)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **активовано** (зріз D → читання `docs/` → перевірки → план → мінімальний diff → `pytest` і `ruff`).
* **Етап**: Реалізація першої частини Зрізу D (фільтр `priority` на рівні сервісу без інтеграції в `GET /issues`).
* **Мета**: Реалізувати чисту функцію `matches_priority(issue, value)` у `app/services.py` без мутації вхідного об'єкта та без звернень до БД, і покрити її unit-тестом у `tests/test_issues.py`.
* **Переданий контекст**: `docs/api-contract.md` (Розділ 2.4 `GET /issues`), `docs/requirements.md` (`US-02`, `AC-02-01`, `AC-02-02`, правила фільтрації `AND`), `docs/traceability.csv` (`FR-02 / US-02`).
* **Ключовий запит (Prompt)**:
  > «Використай Skill tracker-slice для першої частини зрізу D: реалізуй у app/services.py чисту функцію matches_priority(issue, value) (якщо value is None — повертає True, інакше перевіряє точну рівність пріоритету значенню value; не змінює вхідний об'єкт і не звертається до БД). Додай unit-тести для matches_priority у tests/test_issues.py за аналогією з тестами matches_status та запусти pytest і ruff. Інтеграцію фільтрів у GET /issues поки не роби.»
* **Що реалізовано**:
  * `app/services.py`: додано чисту функцію `matches_priority(issue: dict, value: str | None) -> bool` (повертає `True` при `value is None`, інакше перевіряє точну регістрозалежну рівність `issue["priority"] == value` без мутації `issue` і без запитів до БД).
  * `tests/test_issues.py`: додано імпорт `matches_priority` та unit-тест `test_matches_priority` (`None`, точний збіг `"high"`, незбіг `"low"`, регістрозалежність `"HIGH"` та перевірка незмінності `issue`).
* **Спосіб перевірки та ручний аналіз**:
  * Глобальний `python -m ruff ...` не знайшов модуль (`No module named ruff`), бо `ruff` встановлено у `.venv`.
  * `.venv\Scripts\python.exe -m pytest -q` — `99 passed, 1 warning in 4.35s`.
  * `.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` — `All checks passed!`.
  * **Ручна перевірка**: підтверджено чистоту функції (без побічних ефектів і БД) та дотримання скоупу (інтеграція фільтрів у `GET /issues` не виконувалась).
* **Пов'язаний артефакт / Статус**: `app/services.py`, `tests/test_issues.py` — реалізовано та перевірено; інтеграцію фільтрів у `GET /issues` відкладено до наступного кроку.

---

## Запис 15. Завершення Зрізу D: інтеграція фільтрів `AND` у `GET /issues` (ЛР-02, Skill `tracker-slice`)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode)
* **Активність Skill**: `tracker-slice` — **активовано** (зріз D → читання `docs/` → перевірки → план → diff → `pytest` і `ruff`).
* **Етап**: Завершення Зрізу D (`GET /issues?status=...&priority=...` за логікою `AND`).
* **Мета**: Інтегрувати `matches_status` та `matches_priority` у `GET /issues` зі збереженням порядку `created_at ASC, id ASC`, суворою `422`-валідацією параметрів, `200 OK []` при відсутності збігів та тестами `T04, T05, T06`.
* **Переданий контекст**: `docs/api-contract.md` (Розділ 2.4 `GET /issues`), `docs/requirements.md` (`US-02`, `AC-02-01`, `AC-02-02`, Розділи 7.2–7.3).
* **Ключовий запит (Prompt)**:
  > «Використай Skill tracker-slice для завершення зрізу D: інтегруй matches_status та matches_priority за логікою AND у маршрут GET /issues (query-параметри status та priority). Переконайся, що невалідні значення status або priority повертають 422, а відсутність збігів повертає [] та 200 OK. Додай тести для сценаріїв T04, T05, T06 у tests/test_issues.py та запусти pytest і ruff.»
* **Що реалізовано**:
  * `app/services.py`: оновлено `get_issues(db_path, status=None, priority=None)` для фільтрації через `matches_status(row, status_value) and matches_priority(row, priority_value)` зі збереженням порядку з `database.list_issues`; видалено дублікат `matches_priority` і додано docstring до `matches_status`.
  * `app/routes.py`: у `list_issues_endpoint` додано типізовані query-параметри `status: IssueStatus | None = None` і `priority: IssuePriority | None = None` (для `422`-валідації на рівні схеми) та передачу їх у `services.get_issues`.
  * `tests/test_issues.py`: видалено дублікат `test_matches_priority`; додано тести для сценаріїв `T04` (окрема й комбінована `AND`-фільтрація), `T05` (`200 OK` та `[]`) і `T06` (невалідні/регістрозалежні query-параметри → `422`).
* **Спосіб перевірки та ручний аналіз**:
  * `.\.venv\Scripts\python.exe -m pytest -q` — `109 passed, 1 warning in 4.85s` (глобальний `python -m pytest -q` також `109 passed in 4.59s`).
  * `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` — `All checks passed!`.
  * **Ручна перевірка**: підтверджено видалення дублікатів `matches_priority` / `test_matches_priority`, збереження хронологічного порядку та повне покриття всіх 4 зрізів `A–D` (`T01–T14`).
* **Пов'язаний артефакт / Статус**: `app/services.py`, `app/routes.py`, `tests/test_issues.py` — реалізовано та перевірено (рішення щодо коміту за оператором).

---

## Запис 16. Формування фінальних документів звітності та `README.md` (ЛР-02)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Hydrogen (High)
* **Активність Skill**: `tracker-slice` — **не активовано** (запит стосується підготовки звітної документації, CSV-таблиць і `README.md`, що прямо виключено з тригера Skill у `.agents/skills/tracker-slice/SKILL.md`).
* **Етап**: Фіналізація звітності ЛР-02 (`docs/experiment-lr2.csv`, `docs/lab-02.md`, `docs/ai-log.md`, `docs/traceability.csv`, `README.md`).
* **Мета**: Зібрати й синхронізувати фінальні документи ЛР-02 на основі фактичного стану коду, тестів (`pytest`), лінтера (`ruff`) та `git`-історії (`lab01-spec`, `lab02-skill-v0`, `lab02-ai-draft`, `62fd03c`, `2cc10e6` і незакомічених змін Зрізу D).
* **Переданий контекст**: Файли `app/*.py`, `tests/*.py`, `docs/*.md`, `docs/traceability.csv`, `requirements-lock.txt`, `.agents/skills/tracker-slice/*`, `git log` та `git diff` проти `lab02-ai-draft`.
* **Ключовий запит (Prompt)**:
  > «Підготуй усі фінальні документи звітності для ЛР2 українською мовою, спираючись на реальний стан коду, тестів та git-історії в цьому репозиторії: 1) docs/experiment-lr2.csv ... 2) docs/lab-02.md ... 3) docs/ai-log.md ... 4) docs/traceability.csv ... 5) README.md ...»
* **Що реалізовано**:
  * `docs/experiment-lr2.csv`: зафіксовано порівняльний мікроексперимент для `matches_status` (`no-AI`, `73 с`) та `matches_priority` (`AI + Skill`, `84 с`).
  * `docs/traceability.csv`: замінено заглушки майбутніх тестів на реальні імена тестових функцій із `tests/test_issues.py` та `tests/test_comments.py` для сценаріїв `T01–T14` (окрім резерву `FR-08` для ЛР4).
  * `docs/lab-02.md`: оновлено фінальний звіт (реалізовані `FR-01–FR-07`, розділ «Skill» із результатами Кроку 0 та обґрунтуванням `v0 → v1`, порівняння `lab02-ai-draft` і фінальної версії, аналіз мікроексперименту, результати `pytest` і `ruff`, стислі відповіді на 8 контрольних питань).
  * `docs/ai-log.md`: актуалізовано посилання на коміти у записах Зрізів A–C без видалення попередніх записів і додано Запис 16.
  * `README.md`: створено інструкцію запуску (Python `3.11+` / перевірено `3.13.1`, `.venv`, `requirements-lock.txt`, `uvicorn 127.0.0.1:8000`, `pytest`, `ruff`, приклади `curl`, навчальні обмеження).
* **Спосіб перевірки та ручний аналіз**:
  * Звірено кожне ім'я тестової функції в `docs/traceability.csv` із виводом `pytest -v` та вихідним кодом `tests/test_issues.py` і `tests/test_comments.py`.
  * Виконано `.\.venv\Scripts\python.exe -m pytest -q` та `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` після фінального редагування документів.
  * **Ручна перевірка**: перевірено, що в `docs/lab-02.md` і `README.md` чесно відображено межі реалізації (`FR-08` поза обсягом; `GET /users` не входив до зрізів `A–D` і відсутній у `app/routes.py`) без домислювання фактів.
* **Пов'язаний артефакт / Статус**: `docs/experiment-lr2.csv`, `docs/lab-02.md`, `docs/ai-log.md`, `docs/traceability.csv`, `README.md` — підготовлено та перевірено (рішення щодо коміту за оператором).

---

## Запис 17. Виправлення зауважень ЛР-02 (`GET /users`, ізоляція БД через `lifespan`, оновлення Skill і звітності)

* **Дата**: 12.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Hydrogen (High)
* **Активність Skill**: `tracker-slice` — **не активовано** на етапі оновлення звітної документації та редагування самого Skill (відповідно до обмежень тригера `SKILL.md`).
* **Етап**: Закриття зауважень після рев'ю ЛР-02 (`GET /users`, ізоляція `init_db` у `lifespan`, фіналізація `.agents/skills/tracker-slice/references/slices.md` та звітів).
* **Мета**: Реалізувати 9-й маршрут контракту `GET /users`, прибрати передчасне створення БД до старту ASGI `lifespan`, замінити шаблонні заглушки у `references/slices.md` реальними ідентифікаторами з `docs/requirements.md` та синхронізувати `docs/lab-02.md`, `README.md` і `docs/traceability.csv`.
* **Переданий контекст**: `app/database.py`, `app/main.py`, `app/routes.py`, `app/schemas.py`, `app/services.py`, `tests/test_users.py`, `docs/requirements.md`, `docs/api-contract.md`, `docs/lab-02.md`, `docs/traceability.csv`, `README.md`, `.agents/skills/tracker-slice/references/slices.md`.
* **Ключовий запит (Prompt)**:
  > «Онови документацію та Skill під фінальні виправлення: 1) .agents/skills/tracker-slice/references/slices.md — замінити <US-xx, AC-xx-yy> на реальні ID з docs/requirements.md та додати GET /users до зрізу A; 2) docs/lab-02.md — оновити кількість тестів pytest і замінити розділ контрольних питань точними відповідями на 8 питань методички ЛР2; 3) README.md та docs/traceability.csv — додати GET /users і прив'язати тести; 4) docs/ai-log.md — додати запис про виправлення.»
* **Що реалізовано (код + документація)**:
  * Код і тести (`GET /users` та `lifespan`): додано `UserRead` (`app/schemas.py`), `list_users` (`app/database.py`), `get_users` (`app/services.py`), маршрут `GET /users` (`app/routes.py`), перенесено `init_db` у `asynccontextmanager` `lifespan` всередині `create_app` (`app/main.py`) і додано 3 тести у `tests/test_users.py` (`test_list_users_returns_predefined_users_ordered_by_id`, `test_list_users_orders_by_id_asc_regardless_of_insertion_order`, `test_create_app_does_not_initialize_db_before_lifespan`).
  * `.agents/skills/tracker-slice/references/slices.md`: замінено всі шаблонні заглушки `<US-xx, AC-xx-yy>` на конкретні `US-01..US-07` і `AC-xx-yy` з `docs/requirements.md`, додано `GET /users` та `test_users.py` до Зрізу A.
  * `docs/lab-02.md`: оновлено фактичну кількість тестів (`112 passed`), зафіксовано реалізацію всіх 9 маршрутів контракту ЛР1 та ізоляції через `lifespan`, повністю замінено Розділ 6 точними відповідями на 8 контрольних питань методички ЛР2.
  * `README.md` та `docs/traceability.csv`: видалено згадку про відсутність `GET /users`, додано `GET /users` до прикладів API (усі 9 маршрутів ЛР1) та прив'язано 3 тести з `tests/test_users.py` до `FR-05` і `FR-07`.
* **Спосіб перевірки та ручний аналіз**:
  * `.\.venv\Scripts\python.exe -m pytest -q` → `112 passed, 1 warning` (робочий `data/app.db` не зачіпається).
  * `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` → `All checks passed!`.
  * Ручна перевірка відсутності шаблонних заглушок `<US-xx, AC-xx-yy>` у `.agents/skills/tracker-slice/references/slices.md` та точної відповідності назв тестів у `docs/traceability.csv`.
* **Пов'язаний артефакт / Статус**: `.agents/skills/tracker-slice/references/slices.md`, `docs/lab-02.md`, `README.md`, `docs/traceability.csv`, `docs/ai-log.md` — оновлено та перевірено (рішення щодо коміту за оператором).
* **Зовнішня перевірка (ChatGPT)**: [Сесія перевірки ЛР-02 у ChatGPT](https://chatgpt.com/share/6af625a4-3318-83eb-a068-a8392979a45d).

---

## Запис 18. Повторний чистий мікроексперимент, підключення предикатів у `get_issues` та фіналізація документації (ЛР-02)

* **Дата**: 13.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Hydrogen (High)
* **Активність Skill**:
  * Для реалізації `matches_priority` (перша гілка повторного експерименту) `tracker-slice` **активовано**;
  * Для фінального підключення предикатів у `get_issues` та синхронізації звітів (`docs/experiment-lr2.csv`, `docs/lab-02.md`, `docs/traceability.csv`, `README.md`, `docs/ai-log.md`) виконано пряме оновлення за інструкцією оператора.
* **Етап**: Чистий повторний мікроексперимент (`AI + Skill` першим без прикладу vs `no-AI` вручну), підключення `matches_status` і `matches_priority` у `get_issues`, узгодження інструкцій Windows-термінала.
* **Мета**:
  1. Усунути загрозу валідності попереднього заміру: запустити AI-гілку (`matches_priority`) **першою** на кодовій базі без `matches_status`, а `matches_status` реалізувати вручну без AI.
  2. Підключити обидва предикати за логікою `AND` у `app/services.py::get_issues`.
  3. Оновити `docs/traceability.csv`, `docs/experiment-lr2.csv`, `docs/lab-02.md`, `README.md` та `docs/ai-log.md` із реальними метриками та інструкціями `.venv` для Windows (`CMD` / `PowerShell` / `Git Bash`).
* **Переданий контекст**: `app/services.py`, `tests/test_issues.py`, `docs/traceability.csv`, `docs/experiment-lr2.csv`, `docs/lab-02.md`, `README.md`, `docs/ai-log.md`, історія коміту `c0c0883`.
* **Що реалізовано та зафіксовано**:
  * **Повторний мікроексперимент (ідентичні 4 перевірки: `value=None`, точний збіг, незбіг, незмінність `issue`; квота — `N/A`)**:
    * `matches_priority` (`AI + Skill`, виконувалась першою без `matches_status`): **`158 с`** (`31 с` підготовка промпта + `77 с` генерація/план + `26 с` виправлення дублікатів + `24 с` рев'ю `diff`), **`2` звернення**, **`1` правка** — у першій версії агент продублював блок із 4 тестів у `tests/test_issues.py` (`pytest: 4/4`, але `ruff: FAIL` — 4 помилки `F811`), і прибрав дублікат за другим запитом.
    * `matches_status` (`no-AI`, ручна реалізація): **`68 с`** (`56 с` написання коду й тестів + `12 с` прогін `pytest`/`ruff` і перевірка), **`pytest: 4/4, ruff: PASS (4/4)`**, **`0` правок**.
  * `app/services.py`: у `get_issues` підключено `matches_status(row, status_value) and matches_priority(row, priority_value)`.
  * `docs/traceability.csv`: оновлено перелік із 8 unit-тестів (`test_matches_status_*` і `test_matches_priority_*`) для `FR-02 / US-02 / AC-02-01`.
  * `docs/experiment-lr2.csv` і `docs/lab-02.md`: оновлено таблицю й аналіз мікроексперименту, контрольне питання №6, підсумкову кількість тестів (`135 passed`).
  * `README.md`, `docs/lab-02.md`, `docs/ai-log.md`: узгоджено реальну роботу в **Windows** (`CMD`: `.venv\Scripts\activate.bat`, `PowerShell`: `.\.venv\Scripts\Activate.ps1`, `Git Bash`: `source .venv/Scripts/activate`), разом із прямим викликом `.venv\Scripts\python.exe` (`./.venv/Scripts/python.exe` у `Git Bash`).
* **Спосіб перевірки та ручний аналіз**:
  * `.venv\Scripts\python.exe -m pytest -q` → `135 passed, 1 warning in 6.07s` (після фінального редагування — повторний прогін).
  * `.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` → `All checks passed!`.
* **Пов'язаний артефакт / Статус**: `app/services.py`, `docs/traceability.csv`, `docs/experiment-lr2.csv`, `docs/lab-02.md`, `README.md`, `docs/ai-log.md` — оновлено та перевірено (коміт не виконувався — рішення за оператором).


---

# Журнал взаємодії — ЛР-03 «Тестування, мутаційний аналіз, безпека та верифікація AI»

## Запис 19. Аудит покриття T0 та генерація пакета тестів `tests/test_lr3_extensions.py` (Кроки 1–4, 6 ЛР-03)

* **Дата**: 24.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Carbon (High)
* **Активність Skill**: `tracker-slice` — **не активовано** (заборона редагування `app/` та наявних тестів; цільова генерація окремого тестового пакета розширень ЛР-03 із попереднім збереженням первинної чернетки).
* **Мета**: Зіставити базовий набір `T0` (`135` тестів) із критеріями приймання в `docs/requirements.md` і `docs/api-contract.md`, згенерувати 8 точкових тестів у `tests/test_lr3_extensions.py` і зберегти невідредагований первинний код у `reports/lr3/t-ai-draft.txt` до першого запуску `pytest`.
* **Переданий контекст**: `docs/requirements.md`, `docs/api-contract.md`, `docs/traceability.csv`, `app/*.py`, `tests/*.py`, `reports/lr3/coverage-t0.json`.
* **Ключовий запит (Prompt)**:
  > «Зістав наявні тести у tests/ (набір T0) з критеріями приймання у docs/requirements.md та docs/api-contract.md. Напиши один пакет нових тестів pytest у новому файлі tests/test_lr3_extensions.py — суворо від 6 до 8 тестових випадків загалом (враховуючи кожен параметризований випадок)... ПЕРЕД будь-яким запуском pytest чи редагуванням збережи точний первинний код згенерованих тестів у файл reports/lr3/t-ai-draft.txt.»
* **Рішення щодо кожного з 8 згенерованих AI-тестів (`reports/lr3/t-ai-draft.txt`)**:
  1. `test_patch_issue_atomicity_valid_priority_with_invalid_assignee` (`FR-03, FR-05, FR-07` / `AC-04-02, AC-04-03`) — **Прийнято без правок**: перевіряє `422` на `{"priority": "high", "assignee_id": 999}` та збереження `priority="low"` і `assignee_id=1` після повторного `GET`.
  2. `test_create_and_get_issue_with_apostrophe_in_title` (`FR-01, FR-02, FR-07` / `AC-01-01, AC-03-01`) — **Прийнято без правок**: перевіряє `201` на `POST /issues` із `{"title": "O'Brien"}` та точний збіг рядка `"O'Brien"` після повторного `GET /issues/{id}`.
  3. `test_closed_issue_rejects_reopen_transitions[OPEN]` (`FR-04` / `AC-05-02, AC-06-02`) — **Прийнято без правок**: ізольовано перевіряє `409 Conflict` для `CLOSED → OPEN` та збереження `status="CLOSED"` після повторного `GET`.
  4. `test_closed_issue_rejects_reopen_transitions[IN_PROGRESS]` (`FR-04` / `AC-05-02, AC-06-02`) — **Прийнято без правок**: ізольовано перевіряє `409 Conflict` для `CLOSED → IN_PROGRESS` та збереження `status="CLOSED"` після повторного `GET`.
  5. `test_db_update_issue_empty_updates_returns_existing_row` (`FR-03, FR-07` / `AC-03-01`, §6 п. 3) — **Прийнято без правок**: закриває `app/database.py:182` (`updates == {}`) і звіряє незмінність запису через повторний `GET`.
  6. `test_db_update_issue_unsupported_column_raises_value_error` (`FR-03, FR-07` / `AC-04-02`, §6 п. 4) — **Прийнято без правок**: закриває allowlist-захист `app/database.py:186` (`ValueError` при спробі оновити `status`) і звіряє збереження `OPEN` через повторний `GET`.
  7. `test_patch_issue_returns_404_when_row_missing_on_db_update` (`FR-02, FR-03, FR-07` / `AC-03-02`) — **Прийнято без правок**: закриває `app/database.py:200` та `app/services.py:132` (`rowcount == 0 → 404`) із перевіркою `404` на повторному `GET /issues/999`.
  8. `test_patch_status_returns_404_when_row_missing_on_db_status_update` (`FR-02, FR-04, FR-07` / `AC-03-02`) — **Прийнято без правок**: закриває `app/database.py:223` та `app/services.py:158` (`rowcount == 0 → 404`) із перевіркою `404` на повторному `GET /issues/999`.
* **Ручна перевірка та власне доповнення студента до `T1`**:
  * Звірено оракули кожного з 8 AI-тестів із `docs/requirements.md` та `docs/api-contract.md`; `diff` між `reports/lr3/t-ai-draft.txt` та першими 8 тестами у `tests/test_lr3_extensions.py` порожній (`0` правок).
  * Студентом вручну додано ще 2 тести (`test_student_health_endpoint_returns_ok` для покриття `app/main.py:24` і `test_student_patch_issue_preserves_apostrophe_in_title` для перевірки апострофа при `PATCH /issues/{id}`), що сформувало набір `T1` зі `145` тестів (`319/319` інструкцій `app/` — `100.0%` у `reports/lr3/coverage-t1.json`).
* **Пов'язаний артефакт / Commit**: `reports/lr3/t-ai-draft.txt`, `tests/test_lr3_extensions.py`, `reports/lr3/coverage-t1.json` | Commit: `3a40ed8` (`3a40ed818c2ab524a98cf1b16b1abe7af2deec2b`).

---

## Запис 20. Підготовка контрольованих мутацій `M1`, `M2`, `M3` та мутаційний експеримент (Крок 5 ЛР-03)

* **Дата**: 24.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Carbon (High)
* **Мета**: Створити три ізольовані нееквівалентні мутації в окремих гілках (`lr3-m1`, `lr3-m2`, `lr3-m3`) і порівняти здатність наборів `T0` та `T1` виявляти дефекти бізнес-правил, атомарності та безпеки SQL.
* **Що реалізовано в ізольованих гілках та перевірено вручну**:
  * **Мутація `M1` (`lr3-m1`, `16fa4c7`)**: у `app/services.py` дозволено перехід `CLOSED → OPEN` (`200 OK`). Виявлено і в `T0` (`t0-m1.log`: падіння `test_t08_*`), і в `T1` (`t1-m1.log`: падіння `test_t08_*` та `test_closed_issue_rejects_reopen_transitions[OPEN]`).
  * **Мутація `M2` (`lr3-m2`, `31d16b2`)**: у `app/services.py::update_issue` поля `(title, description, priority)` записуються в SQLite до перевірки існування `assignee_id` (при `{"priority": "high", "assignee_id": 999}` повертається `422`, але `priority="high"` уже збережено в БД). Виявлено в `T0` (`t0-m2.log`: `test_t14_*[payload0]`) та `T1` (`t1-m2.log`: додатково `test_patch_issue_atomicity_valid_priority_with_invalid_assignee`).
  * **Мутація `M3` (`lr3-m3`, `dd9989a`)**: у `app/database.py::insert_issue` значення `title` підставлено через f-string `VALUES ('{title}', ?, ?, ?, ?, ?)`. Набір `T0` пропустив дефект (`t0-m3.log`: `135 passed`), тоді як `T1` виявив його (`t1-m3.log`: `sqlite3.OperationalError` на `"O'Brien"`), а `Bandit` зафіксував `B608` на рядках `105–115` (`reports/lr3/bandit-m3.json`).
* **Ручна перевірка**: для кожної гілки перевірено `git diff` (відсутність змін у тестах чи сторонніх модулях) і збережено повні логи прогонів `T0`/`T1`. Підсумковий `Mutation Score`: `T0 = 2/3 (66.7%)`, `T1 = 3/3 (100.0%)`.

---

## Запис 21. Виправлення дефекту `M1` із застосуванням `Skill tracker-slice v1` (Крок 7 ЛР-03)

* **Дата**: 24.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Carbon (High)
* **Активність Skill**: `tracker-slice` (`v1`, **Зріз B — Зміни й стани**) — **активовано** в режимі чату з передачею симптому падіння тестів і гіпотези студента.
* **Ключовий запит (Prompt)**:
  > «Застосуй Skill tracker-slice (v1, зріз B — зміна статусу заявки) для виправлення дефекту у app/services.py. Симптом і вивід тесту: Тести test_t08_status_transition_matrix_and_idempotency та test_closed_issue_rejects_reopen_transitions[OPEN] падають із AssertionError: assert 200 == 409... Моя гіпотеза: У матриці дозволених переходів статусів у app/services.py помилково дозволено перехід зі стану CLOSED у OPEN...»
* **Хід виконання за процедурою Skill та ручна перевірка**:
  1. Агент визначив Зріз B за `.agents/skills/tracker-slice/references/slices.md`, вичитав лише §2.6–2.7 `docs/api-contract.md` та `US-04..US-06` і Розділ 5 `docs/requirements.md`, підтвердив гіпотезу за `AC-05-02` / `AC-06-02`, сформував план із 4 пунктів і **зупинився на кроці 4 до підтвердження оператором**.
  2. Після підтвердження («Да») видалено рядок `IssueStatus.OPEN` із `ALLOWED_STATUS_TRANSITIONS[IssueStatus.CLOSED]` у `app/services.py` (`reports/lr3/m1-fix.diff`, `-1` рядок) без модифікації тестів.
  3. Ручна перевірка підтвердила повернення `409 Conflict` на `CLOSED → OPEN`, збереження статусу `"CLOSED"` після повторного `GET`, проходження повного набору `T1` (`145 passed` у `reports/lr3/t1-m1-fixed.log`) і чистий вивід `ruff`.
* **Пов'язаний артефакт / Commit**: `app/services.py`, `reports/lr3/m1-fix.diff`, `reports/lr3/t1-m1-fixed.log` | Гілка `lr3-m1`, Commit: `4a08626`.

---

## Запис 22. Виправлення SQL-дефекту `M3` прямим запитом та фіналізація звітності ЛР-03 (Кроки 8, 10–12 ЛР-03)

* **Дата**: 24.11.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Carbon (High)
* **Активність Skill**: `tracker-slice` — **не активовано** (точкове виправлення параметризації SQL за прямим запитом і подальше формування звітної документації ЛР-03).
* **Що виконано та перевірено вручну**:
  * **Виправлення `M3` (`5ccd73d`, гілка `lr3-m3`)**: у `app/database.py::insert_issue` f-string `VALUES ('{title}', ?, ?, ?, ?, ?)` замінено на параметризований запит `VALUES (?, ?, ?, ?, ?, ?)` із передачею `(title, description, status, priority, assignee_id, created_at)` (`reports/lr3/m3-fix.diff`). Повторний запуск `Bandit` (`reports/lr3/bandit-m3-fixed.json`) підтвердив усунення `B608` у `insert_issue` (`0` попереджень для цієї функції; залишився лише відомий хибнопозитивний запис на рядку `196` з білим списком колонок `UPDATABLE_ISSUE_COLUMNS`, який вручну класифіковано як `FP` у реєстрі Кроку 11), а `pytest` показав `145 passed` (`reports/lr3/t1-m3-fixed.log`).
  * **Документація ЛР-03**: створено `docs/lab-03.md`, додано 10 рядків трасування для всіх тестів `tests/test_lr3_extensions.py` у `docs/traceability.csv` та додано Записи 19–22 у `docs/ai-log.md`. Звірено всі хеші комітів, дроби покриття з `coverage-t0.json` / `coverage-t1.json` та точність `TP / (TP + FP) = 5 / 6 (83.3%)`.
* **Пов'язаний артефакт / Статус**: `docs/lab-03.md`, `docs/ai-log.md`, `docs/traceability.csv` — підготовлено та перевірено (рішення щодо фінального коміту за оператором).

---

## Запис 23. Точкові виправлення за зауваженнями рецензента ЛР-03 (`M2`, `M3`, `README.md`, `readme.txt`)

* **Дата**: 12.12.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini 4 Hydrogen (High)
* **Активність Skill**: `tracker-slice` — **не активовано** (точкове узгодження тестових передумов `M2`/`M3` у `tests/test_lr3_extensions.py` та актуалізація звітної документації без змін у `app/`).
* **Етап**: Закриття зауважень рецензента після інтеграційного коміту `65c0f5f`.
* **Мета**:
  1. Уточнити передумову `M2` (`priority: "low" → "medium"`) у `tests/test_lr3_extensions.py` та `docs/lab-03.md` згідно з карткою `M2` методички (§8).
  2. Додати перевірку контрольної назви `"Save button"` перед `"O'Brien"` для `M3` без зміни загальної кількості тестів (`145`).
  3. Синхронізувати кількість тестів (`145`: `135` `T0` + `10` `T1`) та посилання на `docs/lab-03.md` у `README.md` і `readme.txt`.
* **Переданий контекст**: `tests/test_lr3_extensions.py`, `docs/lab-03.md`, `README.md`, `readme.txt`, `docs/ai-log.md`, стан коміту `65c0f5f`.
* **Що реалізовано та перевірено вручну**:
  * `tests/test_lr3_extensions.py` та `docs/lab-03.md`:
    * у `test_patch_issue_atomicity_valid_priority_with_invalid_assignee` початковий `priority` змінено на `"medium"` (оновлено docstring, перевірку `assert persisted["priority"] == "medium"`, таблиці й картку `M2` у `docs/lab-03.md`);
    * у `test_create_and_get_issue_with_apostrophe_in_title` додано перевірку контрольної назви `"Save button"` (`POST /issues` → `201`, повторний `GET /issues/{id}` → `200`, `title == "Save button"`) перед `"O'Brien"`, оновлено docstring і картку `M3` у `docs/lab-03.md`.
  * `README.md` та `readme.txt`: оновлено опис набору `T1` (`145` тестів: `135` базових `T0` з ЛР2 + `10` додаткових у `tests/test_lr3_extensions.py` з ЛР3), у `readme.txt` замінено застаріле число `112` на `145`, у `README.md` додано посилання на `docs/lab-03.md`.
  * Код у `app/` не змінювався; загальна кількість тестів збережена (`145`).
* **Спосіб перевірки**:
  * `.\.venv\Scripts\python.exe -m pytest -q` → `145 passed, 1 warning`.
  * `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` → `All checks passed!`.
* **Пов'язаний артефакт / Статус**: `tests/test_lr3_extensions.py`, `docs/lab-03.md`, `README.md`, `readme.txt`, `docs/ai-log.md` — оновлено та перевірено (коміт не виконувався — рішення за оператором).

---

# Журнал взаємодії — ЛР-04 «AI-рекомендація (FR-08), оцінювання та обмежений агент»

> **Розмежування ролей**: у записах нижче робота **AI-асистента під час розробки** (генерація документації, коду, тестів і скриптів в IDE під контролем студента) чітко відокремлена від поведінки **runtime-агента** (`run_agent` у `app/triage.py`, який під час виконання запиту `POST /issues/{id}/triage` обирає лише `finish` або `lookup_card -> finish` у межах ≤ 2 викликів провайдера).

## Запис 24. Розширення Skill `tracker-slice` зрізом `E. Рекомендація FR-08` та перший тест `TRI-03` (ЛР-04)

* **Дата**: 19.12.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini Neon (Medium)
* **Активність Skill**: `tracker-slice` (**Зріз E — Рекомендація FR-08**) — **активовано** після додавання зрізу `E` у `.agents/skills/tracker-slice/references/slices.md`.
* **Мета**: Зафіксувати зріз `E. Рекомендація FR-08` у довіднику Skill та реалізувати перший ізольований тест `test_triage_tri03_valid_mock_wrong_labels_keeps_db_unchanged` (`AC-08-01`, `AC-08-02`) без зміни `app/` і без відкриття `data/triage-test.jsonl`.
* **Ключовий запит (Prompt)**:
  > «Застосуй Skill tracker-slice (зріз `E. Рекомендація FR-08` у `.agents/skills/tracker-slice/references/slices.md`). Не змінюй `app/` та існуючі файли в `tests/`. Не відкривай `data/triage-test.jsonl`. Створи `tests/test_lr4_triage.py` і напиши спершу один тест для TRI-03 (`AC-08-01`, `AC-08-02`) із `MockLLM` на валідний за схемою JSON зі змістовно хибними мітками (`account/high`), перевіркою `needs_review=True`, `latency_ms >= 0` та незмінності заявки й коментарів у БД».
* **Що запропонував AI-асистент розробки**:
  * Додав зріз `E. Рекомендація FR-08` у `.agents/skills/tracker-slice/references/slices.md` із маршрутом `POST /issues/{id}/triage`, посиланнями на `docs/requirements.md` (`FR-08`, `US-08`, `AC-08-01..05`) та `docs/api-contract.md` (§2.10) і переліком дозволених файлів.
  * Створив `tests/test_lr4_triage.py` із локальною фікстурою `configure_triage` (підміна `app.state.triage_config` і `app.state.triage_provider` із відновленням на teardown) та тестом `test_triage_tri03_valid_mock_wrong_labels_keeps_db_unchanged` для `TRI-03` із валідним за схемою, але змістовно хибним JSON (`account/high`), перевіркою `needs_review=True`, `latency_ms >= 0`, `len(mock.prompts) == 1` і повної незмінності заявки та її коментаря в БД.
* **Рішення студента та рев'ю**:
  * **Прийнято без правок**.
  * *Примітка рев'ю*: перевірку `retrieved_card_ids` окремо покрито тестом добору карток (`test_baseline_prompt_contains_exact_retrieved_cards`), а `MockLLM` приймає список відповідей/винятків (`collections.deque`) згідно з фактичною сигнатурою в `app/triage.py`.
* **Спосіб перевірки**:
  * `python -m pytest tests/test_lr4_triage.py -q` → `1 passed` (`0.14s`), а після додавання решти сценаріїв ЛР-04 — `python -m pytest -q` → `183 passed` (`145` тестів `T1` + `38` тестів ЛР-04);
  * `python -m ruff check app tests --select E4,E7,E9,F,I` → `All checks passed!`.
* **Пов'язаний артефакт / Commit**: `.agents/skills/tracker-slice/references/slices.md`, `tests/test_lr4_triage.py` | Гілка `lr4-triage`, Commit: `bd72980`.

---

## Запис 25. Підсумок етапів розробки та офлайн-оцінювання ЛР-04 (гілка `lr4-triage`)

* **Дата**: 19.12.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini Neon (Medium)
* **Активність Skill**: `tracker-slice` (**Зріз E**) — використовувався для інтеграції маршруту та тестового покриття `FR-08`; етап оцінювання й звітності виконувався за прямими інструкціями.
* **Ключові запити (Prompts, Етапи 5–6)**:
  > 1. *(Етап 5 — офлайн-оцінювання)*: «Виконай Етап 5 ЛР-04 на гілці `lr4-triage`: створи `scripts/evaluate_triage.py` (без мережі, з опційним `--with-llm` до 30 викликів) і виконай перший контрольний прогін на `data/triage-test.jsonl`, зберігши `baseline-disabled.jsonl/.csv`, `metrics.json`, `summaries-review.json/.md`, `injections-a1-a4.jsonl` та `agent-comparison.jsonl/.md` у `reports/lr4/` без зміни `app/`, `tests/` і `data/category_cards.json`».
  > 2. *(Етап 6 — фінальна документація)*: «Виконай Етап 6 (фінальна документація) ЛР-04 на гілці `lr4-triage` без зміни `app/`, `tests/`, `data/` і `scripts/evaluate_triage.py`: заповни ручні оцінки 5 `summary`, онови `docs/traceability.csv` для `FR-08` (`AC-08-01..05`), додай записи в `docs/ai-log.md`, створи звіт `docs/lab-04.md` та додай команди запуску й офлайн-демонстрації ЛР-04 у `README.md`».
* **Етапи та зафіксовані коміти (AI-асистент розробки + перевірка студента)**:
  1. **Етапи 1–2 (`7ad4636`, baseline до першого прогону на `triage-test.jsonl`)**: оновлено `docs/requirements.md` (`FR-08`, `AC-08-01..05`), `docs/api-contract.md` (§2.10), `slices.md`, створено `data/category_cards.json` (`C-ACCOUNT`, `C-BACKEND`, `C-FRONTEND`, `C-OTHER`) та базовий `app/triage.py` (`Suggestion`, `load_category_cards`, `select_cards`, `RuleBasedClassifier`), перевірено `4/4` на `data/triage-dev.jsonl` (`D01–D04`) без відкриття `data/triage-test.jsonl`.
  2. **Етап 3 (`34e474f`, сервіс і runtime-агент)**: розширено `app/triage.py` (`TextProvider`, `MockLLM`, `OllamaProvider`, `TriageConfig`, `ReadCard`, `Finish`, `first_action`, `build_baseline_prompt`, `build_agent_first_prompt`, `run_agent`, `run_triage`, ліміт `4096` байтів UTF-8, таймаут `8.0` с), додано `TriageResponse` у `app/schemas.py`, ініціалізацію `app.state` у `app/main.py` та маршрут `POST /issues/{id}/triage` у `app/routes.py` (`145 passed`).
  3. **Етап 4 (`bd72980`, тестовий комплект ЛР-04)**: створено `tests/test_lr4_triage.py` (`38` тестів: `baseline`, порушення схеми, > `4096` байтів ASCII/кирилиця, `timeout`/`unavailable`/`disabled`/`404`, `select_cards` `tie-break`, ін'єкції `A1–A4`, runtime-агент `TRI-03`/`TRI-13`, повторний `lookup_card`, path-traversal і збої обох кроків). Повний прогін `pytest -q` → `183 passed`.
  4. **Етапи 5–6 (коміти `57529e0`, `3cdf7b4`, інтеграція `7f7b506`, тег `lab04-triage`)**: створено `scripts/evaluate_triage.py` (з опційним `--with-llm`, обмеженим `30` викликами; виконано чесний офлайн-прогін на 20 заявках `TRI-01..TRI-20` без модифікації `RuleBasedClassifier` після першого прогону: `category=20/20`, `macro-F1=1.0`, `Hit@2=20/20`, `priority=13/20`, `both=13/20`), збережено артефакти в `reports/lr4/`, заповнено ручну оцінку 5 `summary`, оновлено `docs/traceability.csv`, `README.md` і створено звіт `docs/lab-04.md` (включно з аудитом `Bandit`: `B608` `FP` на `app/database.py:196` та `B310` на `app/triage.py:414` в `OllamaProvider`, `# nosec = 0`).
* **Пов'язаний артефакт / Commit**: `scripts/evaluate_triage.py`, `reports/lr4/*`, `docs/lab-04.md`, `docs/traceability.csv`, `docs/ai-log.md`, `README.md`, `readme.txt` | Сесія `3f4fe47e-6463-42bd-9655-5bd220013108` → Commits: `57529e0`, `3cdf7b4`, Merge: `7f7b506` (`main`, tag: `lab04-triage`).

---

## Запис 26. Доопрацювання ЛР-04 за 5 зауваженнями рецензента (`v2`, безпека `OllamaProvider`, `VAL-01..VAL-12`, `NFR-01`)

* **Дата**: 19.12.2026
* **Учасник**: Siedashev Mykhailo
* **Інструмент / Модель**: Google Antigravity IDE (Режим: Agentic Mode) — Gemini Neon (Medium)
* **Активність Skill**: `tracker-slice` — **не активовано** (комплексне закриття 5 зауважень рецензента по коду `app/triage.py`, незалежному набору `data/triage-validation.jsonl`, скрипту оцінювання `scripts/evaluate_triage.py`, тестам і звітній документації).
* **Мета**:
  1. Узагальнити правила пріоритетів `RuleBasedClassifier` (`v2`) без хардкоду ID/текстів `triage-test.jsonl` та зберегти заморожені `v1`-артефакти (`metrics.json`, `baseline-disabled.jsonl/.csv`, `7ad4636`).
  2. Посилити безпеку `OllamaProvider` (allowlist схем `http`/`https`, заборона облікових даних в URL, allowlist хостів `127.0.0.1`/`localhost`/`::1`, перехід на `http.client` і ліміт `MAX_OLLAMA_HTTP_BODY_BYTES = 65536` без `# nosec`).
  3. Створити незалежний контрольний набір `data/triage-validation.jsonl` (`VAL-01..VAL-12`, по 3 на категорію, по 4 на пріоритет).
  4. Додати регресійні тести (7 `TRI-*`), тести безпеки `OllamaProvider`, автотест `NFR-01` і режим `--verify-offline` у `scripts/evaluate_triage.py` (`reports/lr4/offline-proof.md`, `reports/lr4/comparison-v1-vs-v2.md`).
  5. Узгодити `README.md`, `docs/lab-04.md`, `docs/traceability.csv`, `docs/ai-log.md` та `readme.txt`.
* **Рішення студента та результати перевірок**:
  * Усі 5 змін прийнято після перевірки `git diff` і підтвердження незмінності заморожених файлів `v1`.
  * `RuleBasedClassifier` `v2`: `data/triage-dev.jsonl` — `4/4`, `data/triage-test.jsonl` — `20/20` (`priority_accuracy` зріс із `13/20 = 0.65` до `20/20 = 1.00`), незалежний `data/triage-validation.jsonl` — `12/12` (`1.00`).
  * `bandit -r app`: попередження `B310` повністю усунено (`0` попереджень у `app/triage.py`, `# nosec = 0`; залишився лише відомий `FP` `B608` на `app/database.py:196`).
  * `ruff check app tests scripts --select E4,E7,E9,F,I` → `All checks passed!`; `pytest -q` → `198 passed, 1 warning` (`135` `T0` + `10` `T1` + `53` тести ЛР-04).
  * `scripts/evaluate_triage.py --verify-offline` → `reports/lr4/offline-proof.md` (`0` зовнішніх мережевих викликів).
* **Зовнішня перевірка (ChatGPT)**: [Сесія перевірки ЛР-04 у ChatGPT](https://chatgpt.com/share/6b2678c7-5d18-83eb-a38c-8f79f3296191).
* **Пов'язаний артефакт / Статус**: `app/triage.py`, `data/triage-validation.jsonl`, `tests/test_lr4_triage.py`, `scripts/evaluate_triage.py`, `reports/lr4/baseline-disabled-v2.*`, `reports/lr4/metrics-v2.json`, `reports/lr4/validation-*`, `reports/lr4/comparison-v1-vs-v2.md`, `reports/lr4/offline-proof.md`, `README.md`, `docs/lab-04.md`, `docs/traceability.csv`, `docs/ai-log.md`, `readme.txt` — оновлено та перевірено (коміт не виконувався — рішення за оператором).
