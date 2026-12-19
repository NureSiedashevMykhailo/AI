# Доказ автономного офлайн-запуску без мережі (`NFR-01`)

- **Дата та час (UTC)**: `2026-12-19T12:01:43Z`
- **Версія Python**: `3.13.1 (D:\University\4thCourse\1stTerm\ШуПi\.venv\Scripts\python.exe)`
- **Перехоплення мережі**: `socket.create_connection` заблоковано (`RuntimeError('Network disabled in NFR-01 offline check')`).
- **Кількість спроб зовнішніх мережевих з'єднань**: **`0`**

## Перевірені режими (`POST /issues` + `POST /issues/{id}/triage`)

| Режим | HTTP | `source` | `fallback_used` | `error_code` | `retrieved_card_ids` |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `disabled / baseline` | `200` | `rule_based` | `True` | `disabled` | `[]` |
| `mock / baseline` | `200` | `mock` | `False` | `None` | `['C-ACCOUNT']` |
| `mock / agent` | `200` | `mock` | `False` | `None` | `['C-ACCOUNT']` |

## Команди відтворення (`NFR-01`)

```powershell
.venv\Scripts\python.exe scripts/evaluate_triage.py --verify-offline
.venv\Scripts\python.exe -m pytest tests/test_lr4_triage.py -k test_nfr01_offline_triage -q
```
