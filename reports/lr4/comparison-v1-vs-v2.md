# Порівняння `RuleBasedClassifier` v1 vs v2 (ЛР-04)

Заморожені артефакти `v1` (`reports/lr4/metrics.json`, `baseline-disabled.jsonl/.csv`, коміт `7ad4636`) збережено без змін.

## 1. Зведена таблиця метрик

| Метрика | `v1` на 20 `TRI` (`lr4-baseline-disabled-v1`) | `v2` на 20 `TRI` (`lr4-baseline-disabled-v2`) | `v2` на 12 незалежних `VAL` (`lr4-validation-disabled-v2`) |
| :--- | :---: | :---: | :---: |
| **`category_accuracy`** | `20/20` (`1.00`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`priority_accuracy`** | `13/20` (`0.65`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`both_accuracy`** | `13/20` (`0.65`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`macro_f1_category`** | `1.00` | `1.00` | `1.00` |
| **`hit_at_2`** | `20/20` (`1.00`) | `20/20` (`1.00`) | `12/12` (`1.00`) |
| **`latency_ms` (median / max)** | `0.0 / 1` | `0.0 / 0` | `0.0 / 0` |

## 2. Таблиця 7 виправлених розбіжностей пріоритету (`TRI-*`)

| ID | Очікувано (`expected`) | `v1` (`7ad4636`) | `v2` (оновлені правила) | Статус |
| :--- | :---: | :---: | :---: | :---: |
| `TRI-01` | `frontend/high` | `frontend/medium` | `frontend/high` | **Виправлено** |
| `TRI-05` | `frontend/low` | `frontend/medium` | `frontend/low` | **Виправлено** |
| `TRI-10` | `backend/low` | `backend/medium` | `backend/low` | **Виправлено** |
| `TRI-11` | `account/high` | `account/medium` | `account/high` | **Виправлено** |
| `TRI-15` | `account/low` | `account/medium` | `account/low` | **Виправлено** |
| `TRI-16` | `other/low` | `other/medium` | `other/low` | **Виправлено** |
| `TRI-19` | `other/high` | `other/medium` | `other/high` | **Виправлено** |

## 3. Розбіжності на незалежному наборі `VAL-01..VAL-12`

Розбіжностей на незалежному наборі `data/triage-validation.jsonl` не зафіксовано (`12/12`, `both_accuracy = 1.00`).
