# Архитектура фабрики

## Пайплайн создания агента

```
[1] INTAKE → [2] RESEARCH → [3] DESIGN → [4] BUILD → [5] TEST → [6] DEPLOY → [7] MONITOR
```

### [1] Intake (Оркестратор)
- Принимает заказ (форма / интервью-бот)
- Классифицирует тип агента (sales/support/rag/content/recruiter)
- Создаёт project card с requirements
- Назначает подзадачи агентам

### [2] Research (Исследователь + Психолог)
**Исследователь:**
- Парсит сайт/домен заказчика
- Анализирует конкурентов
- Собирает документы, FAQ, базу знаний
- Формирует domain_knowledge.json

**Психолог:**
- Определяет целевую аудиторию
- Формирует tone of voice
- Прописывает сценарии общения
- Выявляет edge cases и эмоциональные триггеры
- Формирует persona_profile.json

### [3] Design (Архитектор)
- На основе research формирует спецификацию:
  - System prompt
  - Tools (список инструментов агента)
  - Memory strategy (short/long term)
  - Flow (state machine / decision tree)
  - Integrations (API, CRM, email, etc.)
- Выход: agent_spec.yaml

### [4] Build (Нейроучёный + ML-инженеры)
**Нейроучёный:**
- Выбирает модель (Claude/GPT/Llama/Mistral)
- Определяет параметры (temperature, top_p, max_tokens)
- Настраивает eval-метрики
- Решает нужен ли fine-tune / few-shot examples

**ML-инженеры:**
- Генерируют код агента по agent_spec.yaml
- Пишут tools (functions)
- Настраивают интеграции
- Пишут тесты

### [5] Test (IT-команда)
- Unit тесты (tools работают)
- Integration тесты (flow корректен)
- Eval тесты (качество ответов)
- Security тесты (нет утечек данных)
- Load тесты (выдерживает нагрузку)

### [6] Deploy (IT-команда)
- Docker build
- Deploy на Railway/VPS
- Настройка домена/webhook
- Health checks
- Мониторинг

### [7] Monitor (IT-команда + Справочная)
- Логирование всех взаимодействий
- Алерты при падении качества
- Автоматическая корректировка промптов
- Отчёты заказчику
- Feedback → Справочная (обогащение базы)

## Справочная (Knowledge Base)
```
knowledge/
├── patterns/          # шаблоны агентов
│   ├── sales.yaml
│   ├── support.yaml
│   └── rag.yaml
├── prompts/           # проверенные промпты
├── tools/             # переиспользуемые tools
├── evals/             # метрики и бенчмарки
└── projects/          # логи прошлых проектов
    ├── project_001/
    └── project_002/
```

## Межагентная коммуникация
- Message bus (Redis Streams или аналог)
- Каждый агент = микросервис с API
- Оркестратор управляет state machine
- Все решения логируются для аудита
