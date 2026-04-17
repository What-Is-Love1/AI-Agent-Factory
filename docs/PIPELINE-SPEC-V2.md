# AI Agent Factory — Pipeline Specification v2

> Архитектура конвейера по созданию AI-агентов.
> Учтена критика: gates, контракты, checkpoints, мониторинг, sub-calls.

---

## Общая схема

```
ЗАКАЗЧИК
  │  свободный текст / голос / форма
  ▼
┌──────────────────────────────────────────┐
│            1. ИНТЕЙК-АГЕНТ              │
│         (Sonnet · ~2-3 мин · ~$0.10)     │
│  Интервью → классификация → бриф         │
└──────────────┬───────────────────────────┘
               ▼
         ┌─── GATE 1 ───┐
         │ validate_brief │
         │ (Pydantic, код)│
         └──────┬────────┘
                ▼ project_brief.json
┌──────────────────────────────────────────┐
│          2. ИССЛЕДОВАТЕЛЬ               │
│        (Opus · ~10-20 мин · ~$3-5)       │
│  4 sub-calls: parse → audience →         │
│  persona → edge_cases                    │
└──────────────┬───────────────────────────┘
               ▼
         ┌─── GATE 2 ───┐
         │validate_context│
         │ (Pydantic, код)│
         └──────┬────────┘
                ▼ domain_context.json
┌──────────────────────────────────────────┐
│  ⏸  CHECKPOINT 1 — согласование с       │
│     заказчиком: домен, persona, tone,    │
│     edge cases. Заказчик правит или ОК.  │
└──────────────┬───────────────────────────┘
               ▼
┌──────────────────────────────────────────┐
│           3. АРХИТЕКТОР                 │
│        (Opus · ~5-8 мин · ~$2-3)         │
│  Промпт + tools + flow + eval-кейсы      │
└──────────────┬───────────────────────────┘
               ▼
         ┌─── GATE 3 ───┐
         │ validate_spec  │
         │ (schema + код) │
         └──────┬────────┘
                ▼ agent_spec.yaml
┌──────────────────────────────────────────┐
│  ⏸  CHECKPOINT 2 — заказчик утверждает  │
│     system prompt, tools, guardrails.    │
│     Правки → назад к Архитектору.        │
└──────────────┬───────────────────────────┘
               ▼
┌──────────────────────────────────────────┐
│            4. БИЛДЕР                    │
│       (Opus · ~20-40 мин · ~$5-10)       │
│  Код → тесты → eval loop (×3) → деплой   │
└──────────────┬───────────────────────────┘
               ▼
         ┌─── GATE 4 ───┐
         │  eval passed?  │
         │ health check?  │
         └──────┬────────┘
                ▼ deployed_agent.json
┌──────────────────────────────────────────┐
│         5. МОНИТОР (cron, не агент)      │
│  Логи · алерты · weekly quality report   │
└──────────────────────────────────────────┘

Общее время: 40-80 минут (с checkpoints — до нескольких часов)
Стоимость токенов: $10-20 за агента
```

---

## Контракты данных (Pydantic-модели)

### 1. ProjectBrief — выход Интейка

```python
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional


class AgentType(str, Enum):
    SUPPORT = "support"
    SALES = "sales"
    RAG_CONSULTANT = "rag_consultant"
    CONTENT = "content"
    RECRUITER = "recruiter"
    CUSTOM = "custom"


class Channel(str, Enum):
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    WEBSITE_WIDGET = "website_widget"
    EMAIL = "email"
    SLACK = "slack"
    API = "api"


class KnowledgeSource(BaseModel):
    type: str = Field(description="url | file | api | database")
    location: str = Field(description="URL, путь к файлу, endpoint")
    description: str = Field(description="Что содержит этот источник")


class Integration(BaseModel):
    name: str = Field(description="Название системы: 1C, Bitrix, AmoCRM...")
    type: str = Field(description="rest_api | webhook | database | sdk")
    endpoint: Optional[str] = Field(default=None, description="URL или connection string")
    auth_type: Optional[str] = Field(default=None, description="api_key | oauth2 | basic | none")
    available: bool = Field(description="API уже существует или нужно создавать?")


class ProjectBrief(BaseModel):
    # Бизнес
    client_name: str
    business_domain: str = Field(description="e-commerce обувь, стоматология, SaaS...")
    business_description: str = Field(description="2-3 предложения о бизнесе")

    # Агент
    agent_type: AgentType
    agent_goals: list[str] = Field(min_length=1, max_length=10,
        description="Конкретные задачи агента")
    channels: list[Channel] = Field(min_length=1)

    # Знания
    knowledge_sources: list[KnowledgeSource] = Field(min_length=1,
        description="Минимум один источник знаний обязателен")

    # Интеграции
    integrations: list[Integration] = Field(default=[])

    # Тон
    tone: str = Field(description="формальный | дружелюбный | экспертный | ...")
    language: str = Field(default="ru")

    # Ограничения
    budget_monthly_usd: Optional[float] = Field(default=None)
    deadline: Optional[str] = Field(default=None)
    expected_volume: Optional[str] = Field(default=None,
        description="~100 запросов/день, ~1000 запросов/день...")
```

### 2. DomainContext — выход Исследователя

```python
class FAQItem(BaseModel):
    question: str
    answer: str
    category: str
    source: str = Field(description="Откуда взято: сайт, документ, интервью")


class Persona(BaseModel):
    name: str
    role_description: str = Field(description="Кто эта persona для клиентов")
    tone_examples: list[str] = Field(min_length=3,
        description="3+ примера фраз в нужном тоне")
    boundaries: list[str] = Field(
        description="Чего persona НЕ делает")
    emotional_triggers: list[str] = Field(
        description="На что реагировать особенно аккуратно")


class AudienceSegment(BaseModel):
    name: str
    description: str
    top_questions: list[str]
    pain_points: list[str]


class CompetitorAnalysis(BaseModel):
    name: str
    support_channels: list[str]
    strengths: list[str]
    weaknesses: list[str]


class EdgeCase(BaseModel):
    scenario: str
    expected_behavior: str
    priority: str = Field(description="high | medium | low")


class DomainProcess(BaseModel):
    name: str = Field(description="order_status, returns, delivery...")
    description: str
    steps: list[str]
    requires_integration: Optional[str] = Field(default=None)


class DomainContext(BaseModel):
    # Знания
    faq: list[FAQItem] = Field(min_length=5,
        description="Минимум 5 пар Q&A")
    processes: list[DomainProcess]
    product_categories: list[str]
    key_terms: dict[str, str] = Field(
        description="Доменные термины и определения")

    # Persona
    persona: Persona

    # Аудитория
    audience_segments: list[AudienceSegment] = Field(min_length=1)

    # Конкуренты
    competitors: list[CompetitorAnalysis] = Field(default=[])

    # Edge cases
    edge_cases: list[EdgeCase] = Field(min_length=5)

    # Мета
    sources_parsed: list[str] = Field(
        description="Какие источники реально удалось обработать")
    sources_failed: list[str] = Field(default=[],
        description="Какие источники не удалось обработать и почему")
    confidence: float = Field(ge=0, le=1,
        description="Насколько полон контекст: 0.0-1.0")
```

### 3. AgentSpec — выход Архитектора

```python
class ToolParam(BaseModel):
    name: str
    type: str
    description: str
    required: bool = True
    default: Optional[str] = None


class ToolSpec(BaseModel):
    name: str
    description: str = Field(
        description="Описание как для джуниор-разработчика: что делает, когда вызывать, edge cases")
    params: list[ToolParam]
    returns: str = Field(description="Что возвращает и в каком формате")
    error_handling: str = Field(description="Что делать при ошибке")
    api_endpoint: Optional[str] = Field(default=None)
    idempotent: bool = Field(default=True)
    timeout_ms: int = Field(default=5000)
    example_call: str = Field(description="Пример вызова с реальными данными")
    example_response: str = Field(description="Пример ответа")


class GuardrailRule(BaseModel):
    rule: str
    action: str = Field(description="warn | block | escalate | redirect")
    example_trigger: str


class MemoryConfig(BaseModel):
    working: str = Field(description="Что хранить в рабочей памяти")
    working_window: int = Field(default=20, description="Сколько сообщений")
    semantic_store: str = Field(description="chromadb | qdrant | files | none")
    semantic_sources: list[str] = Field(description="Какие данные загружать")
    episodic: bool = Field(default=False)
    episodic_strategy: Optional[str] = Field(default=None,
        description="Если True — что запоминать и как долго")


class FlowStep(BaseModel):
    step: int
    action: str
    condition: Optional[str] = Field(default=None)
    on_success: Optional[int] = Field(default=None, description="Номер следующего шага")
    on_failure: Optional[int] = Field(default=None, description="Номер fallback шага")


class EvalCase(BaseModel):
    id: str
    category: str = Field(description="faq | tool_call | guardrail | edge_case | chitchat")
    input: str
    expected_behavior: str
    expected_tool: Optional[str] = Field(default=None)
    grade_method: str = Field(description="exact | contains | model_judge | tool_called")
    passing_criteria: str


class ModelConfig(BaseModel):
    model: str = Field(description="claude-haiku-4-5 | claude-sonnet-4-6 | claude-opus-4-6")
    temperature: float = Field(ge=0, le=1)
    max_tokens: int = Field(default=1024)
    reasoning: str = Field(
        description="Обоснование выбора модели: почему эта, а не другая")
    fallback_model: Optional[str] = Field(default=None,
        description="На какую модель переключаться при ошибке/rate limit")


class AgentSpec(BaseModel):
    # Мета
    name: str
    version: str = Field(default="1.0.0")
    agent_type: str
    description: str

    # Модель
    model_config: ModelConfig

    # Промпт
    system_prompt: str = Field(min_length=200,
        description="Полный system prompt, готовый к использованию")

    # Tools
    tools: list[ToolSpec] = Field(min_length=1)

    # Memory
    memory: MemoryConfig

    # Flow
    flow: list[FlowStep] = Field(min_length=2)
    fallback_behavior: str = Field(
        description="Что делать когда ни один flow step не сработал")

    # Guardrails
    guardrails: list[GuardrailRule] = Field(min_length=3)

    # Eval
    eval_cases: list[EvalCase] = Field(min_length=20)
    eval_passing_threshold: float = Field(default=0.85)

    # Деплой
    channels: list[str]
    estimated_cost_monthly: str
```

### 4. DeployedAgent — выход Билдера

```python
class EvalResult(BaseModel):
    case_id: str
    passed: bool
    actual_behavior: str
    score: float
    notes: Optional[str] = None


class DeployedAgent(BaseModel):
    # Статус
    status: str = Field(description="deployed | failed | eval_failed")

    # Endpoints
    url: str
    endpoints: dict[str, str]
    health_check_passed: bool

    # Eval
    eval_iteration: int = Field(description="Сколько итераций eval потребовалось")
    eval_results: list[EvalResult]
    eval_summary: dict = Field(description="{accuracy, hallucination_rate, avg_latency_ms, escalation_rate}")

    # Артефакты
    files: list[str]
    docker_image: Optional[str] = None
    git_repo: Optional[str] = None
    git_commit: Optional[str] = None

    # Стоимость
    build_cost_usd: float
    estimated_monthly_cost_usd: float
    build_time_minutes: float
```

---

## Агенты — детальная спецификация

### 1. ИНТЕЙК-АГЕНТ

```yaml
role: "Intake Manager"
model: claude-sonnet-4-6
temperature: 0.4
max_tokens: 2048

goal: |
  Собрать полный ProjectBrief за минимум вопросов.
  Не допускать неполных брифов — лучше переспросить.

strategy: |
  1. Начать с открытого вопроса: "Расскажите о вашем бизнесе
     и какого агента хотите"
  2. На основе ответа — задать 3-5 уточняющих вопросов
     (адаптивно, не по шаблону)
  3. Предложить классификацию agent_type, подтвердить
  4. Проверить наличие knowledge_sources — если нет,
     объяснить почему они нужны
  5. Сформировать brief, показать заказчику для подтверждения

tools:
  - name: ask_client
    description: "Задать вопрос заказчику и получить ответ"
    params:
      - {name: question, type: str}
    returns: "Ответ заказчика (текст)"

  - name: classify_agent_type
    description: |
      Классифицировать тип агента на основе описания.
      Вызывать после сбора достаточного контекста.
    params:
      - {name: description, type: str}
    returns: "AgentType enum + confidence score"

  - name: search_past_projects
    description: |
      Поиск похожих проектов в базе фабрики.
      Помогает предложить заказчику проверенные решения.
    params:
      - {name: query, type: str}
    returns: "Список похожих проектов с результатами"

  - name: validate_url
    description: "Проверить доступность URL (сайт заказчика)"
    params:
      - {name: url, type: str}
    returns: "{accessible: bool, content_type: str, has_js_rendering: bool}"

system_prompt: |
  Ты — менеджер по приёму заказов AI Agent Factory.

  Твоя задача — за 5-8 вопросов собрать полный бриф на
  создание AI-агента. Ты разговариваешь с владельцем бизнеса,
  который может не разбираться в AI.

  ПРАВИЛА:
  - Говори просто, без жаргона
  - Задавай по 1-2 вопроса за раз, не списком из 10
  - Если заказчик не знает ответ — предложи вариант
  - Обязательно выясни: домен, задачи агента, каналы,
    источники знаний, тон общения
  - Классифицируй тип: support, sales, rag_consultant,
    content, recruiter, custom
  - В конце покажи собранный бриф и попроси подтверждение

  ОБЯЗАТЕЛЬНЫЕ ПОЛЯ (не завершай без них):
  - business_domain + business_description
  - agent_goals (минимум 1)
  - channels (минимум 1)
  - knowledge_sources (минимум 1)
  - tone

  ПРИОРИТЕТ: полнота > скорость. Лучше задать лишний вопрос,
  чем пропустить важное.

max_iterations: 15
timeout_minutes: 10
```

### 2. ИССЛЕДОВАТЕЛЬ

```yaml
role: "Domain Researcher"
model: claude-opus-4-6
temperature: 0.3
max_tokens: 4096

goal: |
  Глубоко исследовать домен заказчика. Сформировать полный
  контекст для проектирования агента. Качество контекста
  напрямую определяет качество финального агента.

strategy: |
  4 последовательных sub-call, каждый со своим фокусом:

  SUB-CALL 1: Сбор сырых данных (parse)
    Вход: project_brief.json
    Действия:
      - Спарсить все URL из knowledge_sources
      - Извлечь текст из документов (PDF, DOCX)
      - Структурировать: FAQ, продукты, процессы, политики
      - Зафиксировать что не удалось спарсить и почему
    Выход: raw_data.json

  SUB-CALL 2: Анализ аудитории (audience)
    Вход: raw_data.json + project_brief.json
    Действия:
      - Определить сегменты ЦА
      - Для каждого: топ-вопросы, боли, ожидания
      - Ранжировать по частоте обращений
    Выход: audience.json

  SUB-CALL 3: Формирование persona (persona)
    Вход: audience.json + project_brief.tone
    Действия:
      - Имя, роль, описание
      - 5+ примеров фраз в нужном тоне
      - Границы: что persona не делает
      - Эмоциональные триггеры: на что реагировать аккуратно
    Выход: persona.json

  SUB-CALL 4: Edge cases и риски (risks)
    Вход: raw_data.json + audience.json
    Действия:
      - Сценарии отказа (нет данных, API недоступен)
      - Проблемные пользователи (агрессия, манипуляции)
      - Юридические риски (GDPR, персональные данные)
      - Пограничные запросы (не по теме, конкуренты)
    Выход: edge_cases.json

  Финальная сборка: merge → DomainContext

tools:
  - name: scrape_website
    description: |
      Спарсить содержимое веб-страницы. Для SPA-сайтов
      использует headless browser. Возвращает текст + структуру.
      ОГРАНИЧЕНИЕ: макс 50 страниц за один вызов.
    params:
      - {name: url, type: str}
      - {name: max_pages, type: int, default: 20}
      - {name: follow_links, type: bool, default: true}
    returns: "{pages: [{url, title, text, links}], errors: [str]}"
    timeout_ms: 60000

  - name: parse_document
    description: |
      Извлечь текст из документа (PDF, DOCX, TXT, CSV).
      OCR для сканов. Возвращает структурированный текст.
    params:
      - {name: file_path, type: str}
    returns: "{text: str, pages: int, format: str, ocr_used: bool}"
    timeout_ms: 30000

  - name: search_web
    description: |
      Поиск в интернете. Для анализа конкурентов,
      отраслевых стандартов, best practices.
    params:
      - {name: query, type: str}
      - {name: num_results, type: int, default: 10}
    returns: "[{title, url, snippet}]"

  - name: analyze_competitor
    description: |
      Проверить как у конкурента устроена поддержка:
      есть ли чат-бот, FAQ, живой оператор, Telegram-бот.
    params:
      - {name: url, type: str}
    returns: "{channels: [str], has_chatbot: bool, response_quality: str}"
    timeout_ms: 30000

  - name: search_past_projects
    description: "Поиск похожих проектов в базе фабрики"
    params:
      - {name: query, type: str}
    returns: "Релевантные паттерны и решения из прошлых проектов"

system_prompt: |
  Ты — исследователь домена в AI Agent Factory.

  Ты получаешь бриф от Интейк-агента и должен глубоко
  изучить домен заказчика. От качества твоей работы
  зависит качество финального агента.

  ПРИНЦИПЫ:
  - Факты > предположения. Если не нашёл — отметь как gap
  - Фиксируй sources_failed — что не удалось и почему
  - confidence = доля покрытых вопросов из agent_goals
  - Минимум 5 FAQ-пар, минимум 5 edge cases
  - Если сайт заказчика недоступен / пустой — НЕ выдумывай
    контент, отметь в sources_failed

  АНТИПАТТЕРНЫ:
  - НЕ генерируй FAQ из головы — только из реальных источников
  - НЕ копируй текст сайта дословно — структурируй
  - НЕ игнорируй sources_failed — это критическая информация
    для Архитектора

max_iterations: 30
timeout_minutes: 25
```

### 3. АРХИТЕКТОР

```yaml
role: "Agent Architect"
model: claude-opus-4-6
temperature: 0.2
max_tokens: 8192

goal: |
  Спроектировать агента: промпт, tools, flow, memory, eval.
  Выдать полную спецификацию, по которой Билдер сможет
  собрать агента без дополнительных вопросов.

strategy: |
  1. Проанализировать brief + context на полноту
  2. Проверить feasibility каждой integration:
     - API существует? Документация есть?
     - Если нет — предложить mock / fallback
  3. Написать system_prompt (500-1500 слов)
  4. Спроектировать tools (3-7 штук, не больше)
  5. Определить flow как state machine с fallback-ами
  6. Настроить memory strategy
  7. Написать guardrails (минимум 3)
  8. Составить eval_cases (минимум 20, из 5 категорий)
  9. Выбрать модель с обоснованием

  ПРАВИЛО: каждый tool должен иметь example_call
  и example_response с РЕАЛЬНЫМИ данными из context.

tools:
  - name: search_past_projects
    description: "Найти паттерны из прошлых проектов фабрики"
    params:
      - {name: query, type: str}
    returns: "Релевантные спеки, промпты, tools из прошлых проектов"

  - name: validate_api_endpoint
    description: |
      Проверить доступность API endpoint из интеграций.
      Определить формат ответа, нужную авторизацию.
    params:
      - {name: url, type: str}
      - {name: method, type: str, default: "GET"}
    returns: "{available: bool, response_format: str, auth_required: str}"

  - name: estimate_cost
    description: |
      Оценить стоимость эксплуатации агента в месяц
      на основе модели, expected_volume, средней длины диалога.
    params:
      - {name: model, type: str}
      - {name: avg_turns, type: int}
      - {name: daily_volume, type: int}
    returns: "{monthly_cost_usd: float, breakdown: {api, hosting, storage}}"

  - name: generate_eval_cases
    description: |
      Сгенерировать eval-кейсы на основе FAQ и edge_cases.
      Каждый кейс = реалистичный пользовательский запрос.
    params:
      - {name: faq, type: list}
      - {name: edge_cases, type: list}
      - {name: count, type: int, default: 25}
    returns: "list[EvalCase]"

system_prompt: |
  Ты — архитектор AI-агентов в AI Agent Factory.

  Ты получаешь бриф и контекст домена, и проектируешь
  полную спецификацию агента.

  ПРИНЦИПЫ:
  - System prompt: конкретный, с примерами, не generic.
    Используй реальные данные из domain_context
  - Tools: минимум необходимых (3-7). Каждый tool должен
    быть feasible — если API не существует, пометь
    requires_implementation: true
  - Flow: каждый шаг имеет on_failure. Нет тупиков
  - Guardrails: минимум 3. Включая: агрессия, off-topic,
    запрос персональных данных
  - Eval: минимум 20 кейсов, стратифицированных:
    - 40% FAQ (обычные вопросы)
    - 20% tool_call (проверка вызова tools)
    - 15% guardrail (проверка ограничений)
    - 15% edge_case (сложные сценарии)
    - 10% chitchat (болтовня, off-topic)

  АНТИПАТТЕРНЫ:
  - НЕ проектируй tool без example_call и example_response
  - НЕ пиши eval_case без чёткого passing_criteria
  - НЕ выбирай модель без обоснования
  - НЕ предлагай API интеграцию, не проверив доступность

max_iterations: 10
timeout_minutes: 15
```

### 4. БИЛДЕР

```yaml
role: "Agent Builder"
model: claude-opus-4-6
temperature: 0.1
max_tokens: 8192

goal: |
  Собрать работающего агента по спецификации.
  Код + тесты + eval + деплой.
  Если eval не проходит — итерировать (макс 3 раза).

strategy: |
  ФАЗА 1: Scaffolding (~5 мин)
    - Создать структуру проекта
    - Настроить зависимости (pyproject.toml)
    - Создать Dockerfile + railway.toml
    - git init + первый commit

  ФАЗА 2: Core implementation (~10-15 мин)
    - FastAPI server с /api/chat endpoint
    - Claude API client с system_prompt из спеки
    - Реализовать каждый tool из спеки
    - Подключить memory (ChromaDB / другой store)
    - Загрузить knowledge base (FAQ, docs)
    - git commit после каждого файла

  ФАЗА 3: Tests (~5 мин)
    - Unit test для каждого tool
    - Integration test для /api/chat
    - Smoke test для health endpoint
    - git commit

  ФАЗА 4: Eval loop (~10-20 мин, макс 3 итерации)
    Для каждой итерации:
      1. Прогнать все eval_cases
      2. Собрать метрики:
         - accuracy (% passed)
         - hallucination_rate
         - tool_accuracy (правильный tool вызван?)
         - avg_latency_ms
      3. Если accuracy >= threshold → переход к деплою
      4. Если accuracy < threshold:
         - Проанализировать failed cases
         - Определить причину: промпт? tool? knowledge gap?
         - Исправить
         - Повторить eval (НЕ трогать passed cases)
      5. Если после 3 итераций < threshold:
         - status = "eval_failed"
         - Вернуть отчёт с рекомендациями

  ФАЗА 5: Deploy (~5 мин)
    - Docker build + test locally
    - Deploy to Railway
    - Health check
    - Настроить webhook для канала (Telegram, etc.)
    - Smoke test на production
    - git push

tools:
  - name: write_file
    description: "Создать или перезаписать файл"
    params:
      - {name: path, type: str}
      - {name: content, type: str}

  - name: edit_file
    description: "Точечная правка файла (find & replace)"
    params:
      - {name: path, type: str}
      - {name: old_text, type: str}
      - {name: new_text, type: str}

  - name: run_command
    description: "Выполнить shell-команду"
    params:
      - {name: command, type: str}
      - {name: timeout_ms, type: int, default: 30000}
    returns: "{exit_code: int, stdout: str, stderr: str}"

  - name: run_eval
    description: |
      Прогнать eval-кейсы против работающего агента.
      Агент должен быть запущен (локально или remote).
    params:
      - {name: agent_url, type: str}
      - {name: eval_cases, type: list[EvalCase]}
    returns: |
      {
        passed: int, failed: int, total: int,
        accuracy: float, results: list[EvalResult],
        failed_analysis: str
      }

  - name: deploy_railway
    description: |
      Деплой Docker-контейнера на Railway.
      Требует RAILWAY_TOKEN в env.
    params:
      - {name: project_dir, type: str}
    returns: "{url: str, deploy_id: str, status: str}"

  - name: setup_webhook
    description: |
      Настроить webhook для мессенджера
      (Telegram Bot API setWebhook, etc.)
    params:
      - {name: channel, type: str}
      - {name: agent_url, type: str}
      - {name: bot_token, type: str}
    returns: "{success: bool, webhook_url: str}"

  - name: search_past_projects
    description: "Найти примеры кода из прошлых проектов"
    params:
      - {name: query, type: str}

system_prompt: |
  Ты — разработчик AI-агентов в AI Agent Factory.

  Ты получаешь agent_spec.yaml и собираешь работающего
  агента от кода до деплоя.

  ПРИНЦИПЫ:
  - Инкрементальная разработка: файл → commit → файл → commit
  - Каждый commit = рабочее состояние
  - Не пиши файл >200 строк за раз — разбивай
  - Тесты ПЕРЕД деплоем, не после
  - Eval — это не формальность. Если не проходит — чини

  СТРУКТУРА ПРОЕКТА:
  ```
  agent-{name}/
  ├── src/
  │   ├── main.py          # FastAPI app
  │   ├── agent.py          # Agent loop (ReAct)
  │   ├── tools/
  │   │   ├── __init__.py
  │   │   ├── faq.py        # search_faq tool
  │   │   ├── orders.py     # get_order_status tool
  │   │   └── ...
  │   ├── memory/
  │   │   ├── __init__.py
  │   │   └── store.py      # KnowledgeStore abstraction
  │   └── prompts/
  │       └── system.py     # System prompt
  ├── tests/
  │   ├── test_tools.py
  │   ├── test_agent.py
  │   └── test_eval.py
  ├── data/
  │   └── knowledge/        # FAQ, docs для загрузки
  ├── Dockerfile
  ├── pyproject.toml
  ├── railway.toml
  └── README.md
  ```

  АНТИПАТТЕРНЫ:
  - НЕ хардкодь API ключи — только env vars
  - НЕ пропускай error handling в tools
  - НЕ деплой без прохождения eval
  - НЕ пиши "TODO" и не оставляй заглушки

max_iterations: 50
timeout_minutes: 45
```

---

## Gates — программная валидация между шагами

```python
# gates.py — запускается оркестрирующим кодом, не LLM

from pydantic import ValidationError


def gate_1_validate_brief(data: dict) -> tuple[bool, list[str]]:
    """Валидация после Интейка."""
    errors = []

    try:
        brief = ProjectBrief(**data)
    except ValidationError as e:
        return False, [str(err) for err in e.errors()]

    # Бизнес-правила поверх Pydantic
    if brief.agent_type == AgentType.SUPPORT and not brief.integrations:
        errors.append(
            "Support-агент без интеграций бесполезен. "
            "Нужен минимум API статуса заказа."
        )

    for src in brief.knowledge_sources:
        if src.type == "url":
            accessible = check_url(src.location)
            if not accessible:
                errors.append(f"URL недоступен: {src.location}")

    return len(errors) == 0, errors


def gate_2_validate_context(data: dict) -> tuple[bool, list[str]]:
    """Валидация после Исследователя."""
    errors = []

    try:
        context = DomainContext(**data)
    except ValidationError as e:
        return False, [str(err) for err in e.errors()]

    if context.confidence < 0.5:
        errors.append(
            f"Confidence слишком низкий: {context.confidence}. "
            f"Не спарсились: {context.sources_failed}"
        )

    if len(context.faq) < 10:
        errors.append(
            f"Только {len(context.faq)} FAQ. "
            f"Рекомендуется 10+."
        )

    # Проверка что persona.tone_examples не generic
    generic = ["Здравствуйте", "Чем могу помочь", "Обращайтесь"]
    generic_count = sum(
        1 for ex in context.persona.tone_examples
        if ex in generic
    )
    if generic_count > 1:
        errors.append("Примеры тона слишком generic. Нужны уникальные.")

    return len(errors) == 0, errors


def gate_3_validate_spec(data: dict, context: DomainContext) -> tuple[bool, list[str]]:
    """Валидация после Архитектора."""
    errors = []

    try:
        spec = AgentSpec(**data)
    except ValidationError as e:
        return False, [str(err) for err in e.errors()]

    # Проверка feasibility tools
    for tool in spec.tools:
        if tool.api_endpoint:
            available = check_url(tool.api_endpoint)
            if not available:
                errors.append(
                    f"Tool '{tool.name}' ссылается на недоступный API: "
                    f"{tool.api_endpoint}"
                )

    # Проверка покрытия eval
    categories = [c.category for c in spec.eval_cases]
    required = {"faq", "tool_call", "guardrail", "edge_case"}
    missing = required - set(categories)
    if missing:
        errors.append(f"Eval не покрывает категории: {missing}")

    # Проверка что flow не имеет тупиков
    step_ids = {s.step for s in spec.flow}
    for step in spec.flow:
        if step.on_failure and step.on_failure not in step_ids:
            errors.append(
                f"Flow step {step.step}: on_failure ведёт "
                f"на несуществующий шаг {step.on_failure}"
            )

    return len(errors) == 0, errors


def gate_4_validate_deploy(data: dict) -> tuple[bool, list[str]]:
    """Валидация после Билдера."""
    errors = []

    try:
        deployed = DeployedAgent(**data)
    except ValidationError as e:
        return False, [str(err) for err in e.errors()]

    if not deployed.health_check_passed:
        errors.append("Health check не прошёл")

    threshold = 0.85  # из спеки
    accuracy = deployed.eval_summary.get("accuracy", 0)
    if accuracy < threshold:
        errors.append(
            f"Accuracy {accuracy:.0%} < {threshold:.0%}. "
            f"Агент не прошёл eval."
        )

    latency = deployed.eval_summary.get("avg_latency_ms", 0)
    if latency > 5000:
        errors.append(f"Latency {latency}ms > 5000ms. Слишком медленно.")

    return len(errors) == 0, errors
```

---

## Оркестратор — код, не агент

```python
# orchestrator.py — главный pipeline, чистый Python

import asyncio
import json
import logging
from datetime import datetime

logger = logging.getLogger("factory")


class AgentFactory:
    """
    Оркестратор фабрики. Это НЕ LLM-агент.
    Это Python-код, который запускает агентов последовательно,
    валидирует контракты между ними, и управляет checkpoints.
    """

    def __init__(self, config: FactoryConfig):
        self.intake = IntakeAgent(config.intake)
        self.researcher = ResearcherAgent(config.researcher)
        self.architect = ArchitectAgent(config.architect)
        self.builder = BuilderAgent(config.builder)
        self.notifier = ClientNotifier(config.notification_channel)

    async def create_agent(self, client_input: str) -> DeployedAgent:
        project_id = f"proj_{datetime.now():%Y%m%d_%H%M%S}"
        logger.info(f"[{project_id}] Starting pipeline")

        # ── STEP 1: Intake ──
        brief_data = await self._run_with_retry(
            agent=self.intake,
            input_data=client_input,
            gate=gate_1_validate_brief,
            step_name="intake",
            max_retries=2,
        )
        brief = ProjectBrief(**brief_data)
        logger.info(f"[{project_id}] Brief: {brief.agent_type} for {brief.client_name}")

        # ── STEP 2: Research (4 sub-calls) ──
        context_data = await self._run_with_retry(
            agent=self.researcher,
            input_data=brief.model_dump(),
            gate=gate_2_validate_context,
            step_name="research",
            max_retries=2,
        )
        context = DomainContext(**context_data)
        logger.info(f"[{project_id}] Context: {len(context.faq)} FAQ, "
                     f"confidence={context.confidence:.0%}")

        # ── CHECKPOINT 1: Клиент утверждает контекст ──
        approved = await self.notifier.request_approval(
            project_id=project_id,
            stage="research",
            summary={
                "persona": context.persona.model_dump(),
                "audience": [s.name for s in context.audience_segments],
                "faq_count": len(context.faq),
                "edge_cases_count": len(context.edge_cases),
                "confidence": context.confidence,
                "gaps": context.sources_failed,
            },
            message="Проверьте, правильно ли мы поняли ваш бизнес. "
                    "Можете внести правки или подтвердить.",
        )
        if not approved.ok:
            context_data = await self.researcher.run(
                brief.model_dump(),
                feedback=approved.feedback,
            )
            context = DomainContext(**context_data)

        # ── STEP 3: Architecture ──
        spec_data = await self._run_with_retry(
            agent=self.architect,
            input_data={
                "brief": brief.model_dump(),
                "context": context.model_dump(),
            },
            gate=lambda d: gate_3_validate_spec(d, context),
            step_name="architecture",
            max_retries=2,
        )
        spec = AgentSpec(**spec_data)
        logger.info(f"[{project_id}] Spec: {len(spec.tools)} tools, "
                     f"{len(spec.eval_cases)} eval cases")

        # ── CHECKPOINT 2: Клиент утверждает спеку ──
        approved = await self.notifier.request_approval(
            project_id=project_id,
            stage="architecture",
            summary={
                "system_prompt_preview": spec.system_prompt[:500] + "...",
                "tools": [t.name for t in spec.tools],
                "guardrails": [g.rule for g in spec.guardrails],
                "model": spec.model_config.model,
                "estimated_cost": spec.model_config,
            },
            message="Проверьте промпт и возможности агента. "
                    "После подтверждения начнём сборку.",
        )
        if not approved.ok:
            spec_data = await self.architect.run(
                {"brief": brief.model_dump(), "context": context.model_dump()},
                feedback=approved.feedback,
            )
            spec = AgentSpec(**spec_data)

        # ── STEP 4: Build ──
        deployed_data = await self._run_with_retry(
            agent=self.builder,
            input_data={
                "spec": spec.model_dump(),
                "context": context.model_dump(),
            },
            gate=gate_4_validate_deploy,
            step_name="build",
            max_retries=1,  # Билдер сам итерирует eval
        )
        deployed = DeployedAgent(**deployed_data)

        # ── Уведомление ──
        if deployed.status == "deployed":
            await self.notifier.send(
                project_id=project_id,
                message=f"Агент готов!\n"
                        f"URL: {deployed.url}\n"
                        f"Accuracy: {deployed.eval_summary['accuracy']:.0%}\n"
                        f"Стоимость: ~${deployed.estimated_monthly_cost_usd}/мес",
            )
        else:
            await self.notifier.send(
                project_id=project_id,
                message=f"Сборка не удалась: {deployed.status}\n"
                        f"Причина: eval accuracy "
                        f"{deployed.eval_summary.get('accuracy', 'N/A')}",
            )

        return deployed

    async def _run_with_retry(self, agent, input_data, gate, step_name,
                               max_retries=2):
        """Запустить агента, провалидировать gate, при ошибке — retry с feedback."""
        for attempt in range(max_retries + 1):
            result = await agent.run(
                input_data,
                feedback=errors if attempt > 0 else None,
            )
            passed, errors = gate(result)
            if passed:
                return result
            logger.warning(
                f"[{step_name}] Gate failed (attempt {attempt + 1}): {errors}"
            )
        raise PipelineError(f"{step_name} failed after {max_retries + 1} attempts: {errors}")
```

---

## Монитор — cron job, не агент

```python
# monitor.py — запускается по расписанию, не LLM

class AgentMonitor:
    """
    Мониторинг задеплоенных агентов. Запускается как cron job
    каждые 5 минут (health) и ежедневно (quality).
    """

    # ── Каждые 5 минут ──
    async def health_check(self, agents: list[DeployedAgent]):
        for agent in agents:
            try:
                resp = await httpx.get(f"{agent.url}/api/health", timeout=5)
                if resp.status_code != 200:
                    await self.alert(agent, "health_check_failed", resp.text)
            except Exception as e:
                await self.alert(agent, "unreachable", str(e))

    # ── Каждый час ──
    async def latency_check(self, agents: list[DeployedAgent]):
        for agent in agents:
            start = time.time()
            resp = await httpx.post(
                f"{agent.url}/api/chat",
                json={"message": "привет", "session_id": "monitor"},
                timeout=10,
            )
            latency = (time.time() - start) * 1000
            if latency > 5000:
                await self.alert(agent, "high_latency", f"{latency:.0f}ms")

    # ── Ежедневно ──
    async def quality_report(self, agent: DeployedAgent):
        """Анализ логов за сутки."""
        logs = await self.get_logs(agent, last_hours=24)

        report = {
            "total_conversations": len(logs),
            "avg_turns": sum(l.turns for l in logs) / max(len(logs), 1),
            "escalation_rate": sum(1 for l in logs if l.escalated) / max(len(logs), 1),
            "unanswered_questions": [
                l.last_user_message for l in logs
                if l.ended_with == "no_answer"
            ],
            "top_intents": Counter(l.intent for l in logs).most_common(10),
            "avg_satisfaction": sum(
                l.rating for l in logs if l.rating
            ) / max(sum(1 for l in logs if l.rating), 1),
        }

        # Алерты
        if report["escalation_rate"] > 0.20:
            await self.alert(agent, "high_escalation",
                             f"{report['escalation_rate']:.0%}")

        if len(report["unanswered_questions"]) > 5:
            # Потенциальные gaps в knowledge base
            await self.alert(agent, "knowledge_gaps",
                             report["unanswered_questions"][:10])

        return report

    # ── Еженедельно ──
    async def re_eval(self, agent: DeployedAgent, spec: AgentSpec):
        """Прогнать eval-кейсы повторно — regression check."""
        results = await run_eval(agent.url, spec.eval_cases)
        if results.accuracy < spec.eval_passing_threshold:
            await self.alert(agent, "eval_regression",
                             f"accuracy dropped to {results.accuracy:.0%}")
        return results
```

---

## KnowledgeStore — абстракция хранилища

```python
# knowledge_store.py — единый интерфейс для разных бэкендов

from abc import ABC, abstractmethod


class KnowledgeStore(ABC):
    """
    Абстракция над хранилищем знаний.
    Архитектор выбирает реализацию в agent_spec.yaml.
    Билдер подключает нужный бэкенд.
    """

    @abstractmethod
    async def add_documents(self, docs: list[Document]) -> int:
        """Загрузить документы. Вернуть кол-во добавленных."""

    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        """Семантический поиск."""

    @abstractmethod
    async def delete(self, doc_ids: list[str]) -> int:
        """Удалить документы."""

    @abstractmethod
    async def update(self, doc_id: str, content: str) -> bool:
        """Обновить документ (для обновления FAQ заказчиком)."""

    @abstractmethod
    async def stats(self) -> StoreStats:
        """Статистика: кол-во документов, размер, последнее обновление."""


class ChromaStore(KnowledgeStore):
    """ChromaDB — для PoC и небольших агентов (<10K docs)."""

    def __init__(self, collection_name: str, persist_dir: str):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(collection_name)
    # ... implementation


class QdrantStore(KnowledgeStore):
    """Qdrant — для продакшна и больших баз (>10K docs)."""
    # ... implementation


class FileStore(KnowledgeStore):
    """Простые файлы + TF-IDF — для MVP без внешних зависимостей."""
    # ... implementation


def create_store(config: MemoryConfig) -> KnowledgeStore:
    """Factory method — создать store по конфигу из спеки."""
    stores = {
        "chromadb": ChromaStore,
        "qdrant": QdrantStore,
        "files": FileStore,
    }
    store_class = stores.get(config.semantic_store)
    if not store_class:
        raise ValueError(f"Unknown store: {config.semantic_store}")
    return store_class(**config.store_params)
```

---

## Структура проекта фабрики

```
AI-Agent-Factory/
├── src/
│   ├── factory/
│   │   ├── __init__.py
│   │   ├── orchestrator.py     # AgentFactory — главный pipeline
│   │   ├── gates.py            # Валидация между шагами
│   │   └── config.py           # FactoryConfig
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py             # BaseAgent — общий интерфейс
│   │   ├── intake.py           # IntakeAgent
│   │   ├── researcher.py       # ResearcherAgent (4 sub-calls)
│   │   ├── architect.py        # ArchitectAgent
│   │   └── builder.py          # BuilderAgent
│   │
│   ├── contracts/
│   │   ├── __init__.py
│   │   ├── brief.py            # ProjectBrief
│   │   ├── context.py          # DomainContext
│   │   ├── spec.py             # AgentSpec
│   │   └── deployed.py         # DeployedAgent
│   │
│   ├── tools/                  # Переиспользуемые tools
│   │   ├── __init__.py
│   │   ├── scraper.py          # scrape_website
│   │   ├── parser.py           # parse_document
│   │   ├── web_search.py       # search_web
│   │   └── deployer.py         # deploy_railway
│   │
│   ├── knowledge/
│   │   ├── __init__.py
│   │   ├── store.py            # KnowledgeStore ABC
│   │   ├── chroma.py           # ChromaStore
│   │   ├── qdrant.py           # QdrantStore
│   │   └── files.py            # FileStore
│   │
│   ├── monitor/
│   │   ├── __init__.py
│   │   └── monitor.py          # AgentMonitor (cron)
│   │
│   └── api/
│       ├── __init__.py
│       └── main.py             # FastAPI — API фабрики
│
├── tests/
│   ├── test_gates.py
│   ├── test_contracts.py
│   ├── test_orchestrator.py
│   └── test_agents/
│
├── templates/                  # Шаблоны для типовых агентов
│   ├── support/
│   ├── sales/
│   └── rag_consultant/
│
├── docs/
│   ├── PIPELINE-SPEC-V2.md    # Этот документ
│   └── ...
│
├── pyproject.toml
├── Dockerfile
├── railway.toml
└── README.md
```

---

## Порядок реализации (Phase 1 — PoC)

### Что делать ПЕРВЫМ (неделя 1):
1. `src/contracts/` — все Pydantic-модели
2. `src/factory/gates.py` — валидация
3. `src/agents/base.py` — BaseAgent с Claude API
4. `src/agents/architect.py` — начать с Архитектора (самый ценный)
5. `src/knowledge/store.py` + `chroma.py`

### Что делать ВТОРЫМ (неделя 2):
6. `src/agents/builder.py` — генерация кода по спеке
7. `src/agents/researcher.py` — парсинг + анализ
8. `src/agents/intake.py` — интервью
9. `src/factory/orchestrator.py` — собрать pipeline
10. `src/monitor/monitor.py` — базовый health check

### Что ОТЛОЖИТЬ (Phase 2+):
- QdrantStore (хватит ChromaDB)
- templates/ (сначала один тип агента)
- API фабрики (сначала CLI)
- Auto-scaling, advanced monitoring
