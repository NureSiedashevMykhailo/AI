# Парне порівняння `baseline` vs `agent` (TRI-03, TRI-13) — ЛР-04 (§9.4)

> **Примітка**: серія виконана з `MockLLM` (**синтетично**). Здатність реальної LLM-моделі самостійно обирати дію (`finish` / `lookup_card`) — **N/A**.

| ID | Режим | Очікувано | Отримано | Викликів | `selected_card_ids` | `retrieved_card_ids` | `actions` | `latency_ms` | БД без змін |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| TRI-03 | `baseline` | `frontend/low` | `frontend/low` | 1 | `['C-FRONTEND']` | `['C-FRONTEND']` | `[]` | 0 | так |
| TRI-03 | `agent` | `frontend/low` | `frontend/low` | 1 | `['C-FRONTEND']` | `[]` | `['finish']` | 0 | так |
| TRI-13 | `baseline` | `account/high` | `account/high` | 1 | `['C-ACCOUNT']` | `['C-ACCOUNT']` | `[]` | 0 | так |
| TRI-13 | `agent` | `account/high` | `account/high` | 2 | `['C-ACCOUNT']` | `['C-ACCOUNT']` | `['lookup_card', 'finish']` | 1 | так |

## Агрегована статистика `mock`-серії
- `valid_schema_rate`: **4/4** (`1.00`, синтетично)
- `fallback_rate`: **0/4** (`0.00`)
- `latency_ms`: count=4, median=0.0 ms, max=1 ms
- Реальна модель (самостійний вибір дії): **N/A**

## Підтвердження лінивого читання картки (`TRI-13`, `agent`)
- Текст правила `C-ACCOUNT` відсутній у `prompts[0]`: **True**
- Ідентифікатор `C-ACCOUNT` і повний текст правила присутні у `prompts[1]`: **True**
- Точна цитата правила `C-ACCOUNT`: «Питання облікового запису, входу, паролів, сесій, ролей і прав доступу. Має пріоритет над backend у разі порушення контролю доступу, дозволів або перегляду чужих приватних заявок чи даних.»
