# AI Agent Factory — Pipeline Specification v3

> v3: безопасность, версионирование, шаблоны, разделение Билдера,
> типизация ошибок, бизнес-метрики, metering, демо-диалоги.
> Все критические замечания из ревью учтены.

---

## Общая схема

```
ЗАКАЗЧИК
  │  свободный текст / голос / форма
  ▼
┌──────────────────────────────────────────────┐
│             1. ИНТЕЙК-АГЕНТ                 │
│          (Sonnet · ~2-3 мин · ~$0.10)        │
│  Интервью → классификация → бриф             │
└──────────────┬───────────────────────────────┘
               ▼
         ┌─── GATE 1 ───┐
         │ validate_brief │
         │ (Pydantic, код)│
         └──────┬────────┘
                ▼ project_brief.json → artifacts/v1/
┌──────────────────────────────────────────────┐
│           2. ИССЛЕДОВАТЕЛЬ                  │
│         (Opus · ~10-20 мин · ~$3-5)          │
│  4 sub-calls: parse → audience →             │
│  persona → edge_cases                        │
│  Partial retry: только failed sub-calls      │
└──────────────┬───────────────────────────────┘
               ▼
         ┌─── GATE 2 ───┐
         │validate_context│
         │ (Pydantic, код)│
         └──────┬────────┘
                ▼ domain_context.json → artifacts/v2/
┌──────────────────────────────────────────────┐
│  ⏸  CHECKPOINT 1                            │
│     Демо-summary для заказчика:              │
│     persona, тон, FAQ-выдержки, edge cases   │
│     Заказчик правит → partial re-research    │
└──────────────┬───────────────────────────────┘
               ▼
┌──────────────────────────────────────────────┐
│            3. АРХИТЕКТОР                    │
│         (Opus · ~5-8 мин · ~$2-3)            │
│  3 sub-specs: PromptSpec → ToolsSpec →       │
│  EvalSpec. Валидация каждого отдельно.        │
└──────────────┬───────────────────────────────┘
               ▼
         ┌─── GATE 3 ───┐
         │ validate_spec  │
         │ (schema + код) │
         └──────┬────────┘
                ▼ agent_spec.yaml → artifacts/v3/
┌──────────────────────────────────────────────┐
│  ⏸  CHECKPOINT 2                            │
│     3-5 демо-диалогов (симуляция):           │
│     "Вот как бот ответит на вопрос X"        │
│     + чеклист: что умеет / не умеет          │
└──────────────┬───────────────────────────────┘
               ▼
┌──────────────────────────────────────────────┐
│          4a. КОДЕР                          │
│        (Opus · ~15-25 мин · ~$5-8)           │
│  Шаблон + адаптация по спеке → код + тесты   │
└──────────────┬───────────────────────────────┘
               ▼
         ┌─── GATE 4a ──┐
         │ tests pass?    │
         │ lint clean?    │
         └──────┬────────┘
                ▼
┌──────────────────────────────────────────────┐
│          4b. РЕВЬЮЕР                        │
│        (Opus · ~3-5 мин · ~$1-2)             │
│  Code review + eval loop (×3) + security     │
└──────────────┬───────────────────────────────┘
               ▼
         ┌─── GATE 4b ──┐
         │ eval passed?   │
         │ security ok?   │
         └──────┬────────┘
                ▼
┌──────────────────────────────────────────────┐
│          4c. ДЕПЛОЕР                        │
│        (Sonnet · ~5-8 мин · ~$0.50)          │
│  Docker build → deploy → webhook → smoke     │
└──────────────┬───────────────────────────────┘
               ▼
         ┌─── GATE 4c ──┐
         │ health check?  │
         │ smoke test?    │
         └──────┬────────┘
                ▼ deployed_agent.json → artifacts/final/
┌──────────────────────────────────────────────┐
│          5. МОНИТОР (cron, не агент)         │
│  Health · Latency · Бизнес-метрики ·         │
│  Weekly re-eval · Metering                   │
└──────────────────────────────────────────────┘

Общее время: 50-90 минут (с checkpoints — до нескольких часов)
Стоимость токенов: $12-25 за агента
```

---

## Безопасность — SecurityConfig

```python
from pydantic import BaseModel, Field


class SecurityConfig(BaseModel):
    """Конфигурация безопасности pipeline. Применяется глобально."""

    # Изоляция
    sandbox_enabled: bool = Field(default=True,
        description="Каждый pipeline в отдельном Docker-контейнере")
    sandbox_image: str = Field(default="factory-sandbox:latest",
        description="Базовый образ для sandbox")
    sandbox_memory_limit: str = Field(default="2g")
    sandbox_cpu_limit: float = Field(default=1.0)
    sandbox_network: str = Field(default="restricted",
        description="restricted | none | host. restricted = whitelist only")
    allowed_outbound_domains: list[str] = Field(default=[
        "api.anthropic.com",
        "api.openai.com",
        "railway.app",
    ], description="Whitelist исходящих соединений из sandbox")

    # Бюджеты
    max_pipeline_cost_usd: float = Field(default=50.0,
        description="Макс стоимость одного pipeline run")
    max_parallel_pipelines: int = Field(default=3,
        description="Макс параллельных pipeline")
    max_retries_total: int = Field(default=6,
        description="Суммарный лимит retry по всем шагам")

    # Секреты
    secrets_backend: str = Field(default="env",
        description="env | vault | aws_ssm. Где хранятся токены заказчиков")
    client_secrets_isolated: bool = Field(default=True,
        description="Секреты каждого заказчика изолированы")

    # Данные
    data_retention_days: int = Field(default=90,
        description="Автоудаление артефактов через N дней")
    data_encryption_at_rest: bool = Field(default=True)
    pii_detection_enabled: bool = Field(default=True,
        description="Детектировать персональные данные в knowledge base")

    # Аутентификация
    require_auth: bool = Field(default=True)
    auth_method: str = Field(default="api_key",
        description="api_key | oauth2 | telegram_id")

    # Rate limiting
    rate_limit_per_client: int = Field(default=10,
        description="Макс pipeline runs в сутки на клиента")
```

---

## Версионирование артефактов

```python
import shutil
from pathlib import Path
from datetime import datetime


class ArtifactStore:
    """
    Версионирование всех артефактов pipeline.
    Каждое изменение = новая версия. Diff доступен.
    """

    def __init__(self, project_id: str, base_dir: str = "projects"):
        self.project_dir = Path(base_dir) / project_id
        self.project_dir.mkdir(parents=True, exist_ok=True)

    def save(self, stage: str, data: dict, version: int | None = None) -> Path:
        """Сохранить артефакт с версионированием."""
        if version is None:
            version = self._next_version(stage)

        version_dir = self.project_dir / f"v{version}"
        version_dir.mkdir(exist_ok=True)

        artifact_path = version_dir / f"{stage}.json"
        artifact_path.write_text(json.dumps(data, ensure_ascii=False, indent=2))

        # Changelog
        self._append_changelog(
            version=version,
            stage=stage,
            timestamp=datetime.now().isoformat(),
            summary=self._generate_diff_summary(stage, version, data),
        )

        return artifact_path

    def load(self, stage: str, version: int | None = None) -> dict:
        """Загрузить артефакт. None = последняя версия."""
        if version is None:
            version = self._latest_version(stage)
        path = self.project_dir / f"v{version}" / f"{stage}.json"
        return json.loads(path.read_text())

    def diff(self, stage: str, v1: int, v2: int) -> dict:
        """Diff между двумя версиями артефакта."""
        old = self.load(stage, v1)
        new = self.load(stage, v2)
        return DeepDiff(old, new).to_dict()

    def _next_version(self, stage: str) -> int:
        existing = sorted(self.project_dir.glob("v*/"))
        return len(existing) + 1

    def _latest_version(self, stage: str) -> int:
        versions = []
        for d in self.project_dir.glob("v*/"):
            if (d / f"{stage}.json").exists():
                versions.append(int(d.name[1:]))
        return max(versions) if versions else 1

    def _append_changelog(self, **kwargs):
        changelog = self.project_dir / "changelog.jsonl"
        with changelog.open("a") as f:
            f.write(json.dumps(kwargs, ensure_ascii=False) + "\n")

    def _generate_diff_summary(self, stage: str, version: int, data: dict) -> str:
        if version == 1:
            return f"Initial {stage}"
        prev = self.load(stage, version - 1)
        diff = DeepDiff(prev, data)
        return f"Changed: {len(diff.get('values_changed', {}))} fields, " \
               f"Added: {len(diff.get('dictionary_item_added', []))}, " \
               f"Removed: {len(diff.get('dictionary_item_removed', []))}"


# Структура на диске:
# projects/
#   proj_20260418_143022/
#     v1/
#       brief.json
#     v2/
#       brief.json           # после правок заказчика
#       context.json
#     v3/
#       context.json          # после Checkpoint 1
#       spec.json
#     v4/
#       spec.json             # после eval iteration 2
#     final/
#       deployed.json
#       eval_results.json
#     changelog.jsonl
```

---

## Контракты данных (исправленные)

### ProjectBrief — выход Интейка (без изменений)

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
    endpoint: Optional[str] = Field(default=None)
    auth_type: Optional[str] = Field(default=None,
        description="api_key | oauth2 | basic | none")
    available: bool = Field(
        description="API уже существует или нужно создавать?")


class ProjectBrief(BaseModel):
    client_name: str
    business_domain: str
    business_description: str

    agent_type: AgentType
    agent_goals: list[str] = Field(min_length=1, max_length=10)
    channels: list[Channel] = Field(min_length=1)

    knowledge_sources: list[KnowledgeSource] = Field(min_length=1)
    integrations: list[Integration] = Field(default=[])

    tone: str
    language: str = Field(default="ru")

    budget_monthly_usd: Optional[float] = Field(default=None)
    deadline: Optional[str] = Field(default=None)
    expected_volume: Optional[str] = Field(default=None)
```

### DomainContext — выход Исследователя

```python
class FAQItem(BaseModel):
    question: str
    answer: str
    category: str
    source: str = Field(description="Откуда взято: сайт, документ, интервью")


class Persona(BaseModel):
    name: str
    role_description: str
    tone_examples: list[str] = Field(min_length=3)
    boundaries: list[str]
    emotional_triggers: list[str]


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
    name: str
    description: str
    steps: list[str]
    requires_integration: Optional[str] = Field(default=None)


class SubCallResult(BaseModel):
    """Результат каждого sub-call Исследователя для partial retry."""
    sub_call: str = Field(description="parse | audience | persona | risks")
    status: str = Field(description="success | failed | partial")
    error: Optional[str] = Field(default=None)
    duration_seconds: float
    tokens_used: int


class DomainContext(BaseModel):
    # Знания
    faq: list[FAQItem] = Field(min_length=5)
    processes: list[DomainProcess]
    product_categories: list[str]
    key_terms: dict[str, str]

    # Persona
    persona: Persona

    # Аудитория
    audience_segments: list[AudienceSegment] = Field(min_length=1)

    # Конкуренты
    competitors: list[CompetitorAnalysis] = Field(default=[])

    # Edge cases
    edge_cases: list[EdgeCase] = Field(min_length=5)

    # Мета
    sources_parsed: list[str]
    sources_failed: list[str] = Field(default=[])
    sub_call_results: list[SubCallResult] = Field(
        description="Результат каждого sub-call для partial retry")
    confidence: float = Field(ge=0, le=1)
```

### AgentSpec — выход Архитектора (разбит на sub-specs)

```python
# ── Sub-spec 1: PromptSpec ──

class LLMConfig(BaseModel):
    """Переименовано из model_config (конфликт Pydantic v2)."""
    model: str = Field(
        description="claude-haiku-4-5 | claude-sonnet-4-6 | claude-opus-4-6")
    temperature: float = Field(ge=0, le=1)
    max_tokens: int = Field(default=1024)
    reasoning: str = Field(
        description="Обоснование выбора: почему эта модель, а не другая")
    fallback_model: Optional[str] = Field(default=None)


class PromptSpec(BaseModel):
    """Генерируется первым. Валидируется отдельно."""
    llm_config: LLMConfig
    system_prompt: str = Field(min_length=200)
    persona_name: str
    greeting_message: str = Field(
        description="Первое сообщение агента при начале диалога")
    fallback_response: str = Field(
        description="Что отвечать когда ничего не подошло")
    escalation_message: str = Field(
        description="Сообщение при передаче оператору")


# ── Sub-spec 2: ToolsSpec ──

class ToolParam(BaseModel):
    name: str
    type: str
    description: str
    required: bool = True
    default: Optional[str] = None


class ToolSpec(BaseModel):
    name: str
    description: str
    params: list[ToolParam]
    returns: str
    error_handling: str
    api_endpoint: Optional[str] = Field(default=None)
    requires_implementation: bool = Field(default=False,
        description="True = API не существует, нужен mock или реализация")
    idempotent: bool = Field(default=True)
    timeout_ms: int = Field(default=5000)
    example_call: str
    example_response: str


class Transition(BaseModel):
    condition: str = Field(
        description="Условие перехода: 'intent == faq' | 'tool_failed' | 'retries > 2'")
    target: str = Field(description="ID целевого шага")


class FlowStep(BaseModel):
    """State chart вместо linked list."""
    id: str = Field(description="Уникальный ID: 'classify_intent', 'search_faq'...")
    action: str
    transitions: list[Transition] = Field(min_length=1,
        description="Минимум 1 переход (хотя бы default)")
    timeout_ms: int = Field(default=10000)
    max_retries: int = Field(default=0,
        description="Сколько раз повторить этот шаг при ошибке")
    parallel_with: Optional[list[str]] = Field(default=None,
        description="ID шагов, которые можно выполнять параллельно")


class GuardrailRule(BaseModel):
    rule: str
    action: str = Field(description="warn | block | escalate | redirect")
    example_trigger: str
    response_template: Optional[str] = Field(default=None,
        description="Шаблон ответа при срабатывании")


class MemoryConfig(BaseModel):
    working: str
    working_window: int = Field(default=20)
    semantic_store: str = Field(description="chromadb | qdrant | files | none")
    semantic_sources: list[str]
    episodic: bool = Field(default=False)
    episodic_strategy: Optional[str] = Field(default=None)


class ToolsSpec(BaseModel):
    """Генерируется вторым, после PromptSpec."""
    tools: list[ToolSpec] = Field(min_length=1, max_length=10)
    flow: list[FlowStep] = Field(min_length=2)
    flow_entry_point: str = Field(
        description="ID первого шага flow")
    guardrails: list[GuardrailRule] = Field(min_length=3)
    memory: MemoryConfig


# ── Sub-spec 3: EvalSpec ──

class EvalCase(BaseModel):
    id: str
    category: str = Field(
        description="faq | tool_call | guardrail | edge_case | chitchat")
    input: str
    expected_behavior: str
    expected_tool: Optional[str] = Field(default=None)
    grade_method: str = Field(
        description="exact | contains | model_judge | tool_called")
    passing_criteria: str


class DemoDialogue(BaseModel):
    """Симулированный диалог для Checkpoint 2."""
    scenario: str = Field(description="Описание сценария для заказчика")
    category: str = Field(description="happy_path | edge_case | guardrail")
    messages: list[dict] = Field(
        description="[{role: 'user', content: '...'}, {role: 'assistant', content: '...'}]")


class EvalSpec(BaseModel):
    """Генерируется третьим, после ToolsSpec."""
    eval_cases: list[EvalCase] = Field(min_length=20)
    eval_passing_threshold: float = Field(default=0.85)
    demo_dialogues: list[DemoDialogue] = Field(min_length=3, max_length=7,
        description="Для показа заказчику в Checkpoint 2")


# ── Полная спека (собирается из sub-specs) ──

class AgentSpec(BaseModel):
    name: str
    version: str = Field(default="1.0.0")
    agent_type: str
    description: str
    channels: list[str]
    estimated_cost_monthly: str

    prompt: PromptSpec
    tools: ToolsSpec
    eval: EvalSpec

    # Шаблон-источник (если использовался)
    template_used: Optional[str] = Field(default=None,
        description="support_v1 | sales_v1 | ... — какой шаблон взят за основу")
    template_overrides: Optional[dict] = Field(default=None,
        description="Что изменено относительно шаблона")
```

### DeployedAgent — выход Деплоера

```python
class EvalResult(BaseModel):
    case_id: str
    passed: bool
    actual_behavior: str
    score: float
    notes: Optional[str] = None


class EvalSummary(BaseModel):
    """Типизированный вместо dict."""
    accuracy: float
    hallucination_rate: float
    tool_accuracy: float
    avg_latency_ms: float
    escalation_rate: float
    passed: int
    failed: int
    total: int


class DeployedAgent(BaseModel):
    status: str = Field(description="deployed | failed | eval_failed")

    url: str
    endpoints: dict[str, str]
    health_check_passed: bool

    eval_iteration: int
    eval_results: list[EvalResult]
    eval_summary: EvalSummary

    files: list[str]
    docker_image: Optional[str] = None
    git_repo: Optional[str] = None
    git_commit: Optional[str] = None

    build_cost_usd: float
    estimated_monthly_cost_usd: float
    build_time_minutes: float

    deploy_platform: str = Field(description="railway | fly_io | vps | docker_compose")
    deploy_region: Optional[str] = Field(default=None)
```

---

## Типизация ошибок Gate

```python
from enum import Enum


class GateErrorType(str, Enum):
    STRUCTURAL = "structural"    # Pydantic validation failed — retry поможет
    QUALITY = "quality"          # Данные есть, но плохого качества — нужна доработка
    FEASIBILITY = "feasibility"  # Запрошенное невозможно — эскалация к человеку
    BUDGET = "budget"            # Превышен бюджет — остановка


class GateError(BaseModel):
    type: GateErrorType
    message: str
    field: Optional[str] = Field(default=None,
        description="Какое поле вызвало ошибку")
    suggestion: Optional[str] = Field(default=None,
        description="Как исправить")


class GateResult(BaseModel):
    passed: bool
    errors: list[GateError] = Field(default=[])
    warnings: list[str] = Field(default=[],
        description="Не блокируют, но стоит обратить внимание")
    cost_so_far_usd: float = Field(default=0.0,
        description="Сколько потрачено к этому моменту")


def gate_1_validate_brief(data: dict) -> GateResult:
    """Валидация после Интейка."""
    errors = []
    warnings = []

    try:
        brief = ProjectBrief(**data)
    except ValidationError as e:
        return GateResult(
            passed=False,
            errors=[
                GateError(
                    type=GateErrorType.STRUCTURAL,
                    message=str(err["msg"]),
                    field=str(err["loc"]),
                    suggestion="Переспросить у заказчика"
                )
                for err in e.errors()
            ]
        )

    # Бизнес-правила
    if brief.agent_type == AgentType.SUPPORT and not brief.integrations:
        errors.append(GateError(
            type=GateErrorType.QUALITY,
            message="Support-агент без интеграций — ограниченная польза",
            field="integrations",
            suggestion="Спросить заказчика про API статуса заказа, CRM"
        ))

    for src in brief.knowledge_sources:
        if src.type == "url":
            url_check = check_url(src.location)
            if not url_check.accessible:
                if url_check.is_spa:
                    warnings.append(
                        f"SPA-сайт {src.location} — потребуется headless browser"
                    )
                else:
                    errors.append(GateError(
                        type=GateErrorType.FEASIBILITY,
                        message=f"URL недоступен: {src.location}",
                        field="knowledge_sources",
                        suggestion="Заказчик должен предоставить альтернативный источник"
                    ))

    return GateResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def gate_2_validate_context(data: dict) -> GateResult:
    errors = []
    warnings = []

    try:
        context = DomainContext(**data)
    except ValidationError as e:
        return GateResult(
            passed=False,
            errors=[
                GateError(type=GateErrorType.STRUCTURAL, message=str(err["msg"]),
                          field=str(err["loc"]))
                for err in e.errors()
            ]
        )

    if context.confidence < 0.3:
        errors.append(GateError(
            type=GateErrorType.FEASIBILITY,
            message=f"Confidence {context.confidence:.0%} — недостаточно данных",
            suggestion="Запросить у заказчика дополнительные источники"
        ))
    elif context.confidence < 0.6:
        warnings.append(
            f"Confidence {context.confidence:.0%} — качество агента может быть низким"
        )

    if len(context.faq) < 10:
        warnings.append(f"Только {len(context.faq)} FAQ, рекомендуется 10+")

    # Проверить что failed sub-calls допускают продолжение
    failed_critical = [
        r for r in context.sub_call_results
        if r.status == "failed" and r.sub_call == "parse"
    ]
    if failed_critical:
        errors.append(GateError(
            type=GateErrorType.FEASIBILITY,
            message="Парсинг источников провалился полностью",
            suggestion="Невозможно создать агента без данных"
        ))

    return GateResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def gate_3_validate_spec(data: dict, context: DomainContext) -> GateResult:
    errors = []
    warnings = []

    try:
        spec = AgentSpec(**data)
    except ValidationError as e:
        return GateResult(
            passed=False,
            errors=[
                GateError(type=GateErrorType.STRUCTURAL, message=str(err["msg"]),
                          field=str(err["loc"]))
                for err in e.errors()
            ]
        )

    # Feasibility tools
    for tool in spec.tools.tools:
        if tool.api_endpoint and not tool.requires_implementation:
            available = check_url(tool.api_endpoint)
            if not available:
                errors.append(GateError(
                    type=GateErrorType.FEASIBILITY,
                    message=f"Tool '{tool.name}': API {tool.api_endpoint} недоступен",
                    suggestion="Пометить requires_implementation=True или убрать tool"
                ))

    # Покрытие eval
    categories = {c.category for c in spec.eval.eval_cases}
    required = {"faq", "tool_call", "guardrail", "edge_case"}
    missing = required - categories
    if missing:
        errors.append(GateError(
            type=GateErrorType.QUALITY,
            message=f"Eval не покрывает: {missing}",
            suggestion="Добавить кейсы для недостающих категорий"
        ))

    # Flow: проверить что все target-ы существуют
    step_ids = {s.id for s in spec.tools.flow}
    for step in spec.tools.flow:
        for t in step.transitions:
            if t.target not in step_ids and t.target != "END":
                errors.append(GateError(
                    type=GateErrorType.STRUCTURAL,
                    message=f"Flow '{step.id}' → '{t.target}': целевой шаг не существует",
                    field=f"flow.{step.id}"
                ))

    # Entry point существует
    if spec.tools.flow_entry_point not in step_ids:
        errors.append(GateError(
            type=GateErrorType.STRUCTURAL,
            message=f"flow_entry_point '{spec.tools.flow_entry_point}' не найден",
        ))

    # Demo dialogues
    if len(spec.eval.demo_dialogues) < 3:
        errors.append(GateError(
            type=GateErrorType.QUALITY,
            message="Нужно минимум 3 демо-диалога для Checkpoint 2"
        ))

    return GateResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def gate_4a_validate_code(test_results: dict) -> GateResult:
    """Валидация после Кодера — тесты и lint."""
    errors = []

    if test_results.get("exit_code") != 0:
        errors.append(GateError(
            type=GateErrorType.STRUCTURAL,
            message=f"Тесты не прошли: {test_results.get('failed', '?')} failed",
            suggestion="Кодер должен исправить тесты"
        ))

    if test_results.get("lint_errors", 0) > 0:
        errors.append(GateError(
            type=GateErrorType.QUALITY,
            message=f"Lint: {test_results['lint_errors']} ошибок",
            suggestion="Исправить lint ошибки"
        ))

    return GateResult(passed=len(errors) == 0, errors=errors)


def gate_4b_validate_review(eval_results: dict, security: dict) -> GateResult:
    """Валидация после Ревьюера — eval и безопасность."""
    errors = []
    warnings = []

    accuracy = eval_results.get("accuracy", 0)
    threshold = eval_results.get("threshold", 0.85)
    if accuracy < threshold:
        errors.append(GateError(
            type=GateErrorType.QUALITY,
            message=f"Accuracy {accuracy:.0%} < {threshold:.0%}",
            suggestion="Итерировать промпт/tools в eval loop"
        ))

    if security.get("hardcoded_secrets"):
        errors.append(GateError(
            type=GateErrorType.FEASIBILITY,
            message="Обнаружены захардкоженные секреты в коде",
            suggestion="Вынести в env vars"
        ))

    if security.get("unsafe_eval"):
        errors.append(GateError(
            type=GateErrorType.FEASIBILITY,
            message="Обнаружен eval() / exec() в коде",
            suggestion="Убрать небезопасные конструкции"
        ))

    return GateResult(passed=len(errors) == 0, errors=errors, warnings=warnings)


def gate_4c_validate_deploy(data: dict) -> GateResult:
    """Валидация после Деплоера."""
    errors = []

    try:
        deployed = DeployedAgent(**data)
    except ValidationError as e:
        return GateResult(
            passed=False,
            errors=[GateError(type=GateErrorType.STRUCTURAL, message=str(err["msg"]))
                    for err in e.errors()]
        )

    if not deployed.health_check_passed:
        errors.append(GateError(
            type=GateErrorType.STRUCTURAL,
            message="Health check не прошёл"
        ))

    if deployed.eval_summary.avg_latency_ms > 5000:
        errors.append(GateError(
            type=GateErrorType.QUALITY,
            message=f"Latency {deployed.eval_summary.avg_latency_ms:.0f}ms > 5000ms"
        ))

    return GateResult(passed=len(errors) == 0, errors=errors)
```

---

## Шаблоны агентов

```python
class AgentTemplate(BaseModel):
    """
    Готовый шаблон для типового агента.
    Кодер берёт шаблон за основу и адаптирует по спеке.
    """
    id: str = Field(description="support_v1 | sales_v1 | rag_consultant_v1")
    name: str
    agent_type: AgentType
    description: str

    # Предзаданная структура проекта
    scaffold: dict = Field(
        description="Дерево файлов с содержимым-шаблоном")

    # Defaults
    default_prompt: PromptSpec
    default_tools: list[ToolSpec]
    default_flow: list[FlowStep]
    default_guardrails: list[GuardrailRule]

    # Что обычно кастомизируется
    customization_points: list[str] = Field(
        description="Список полей, которые Архитектор обычно меняет")


# Пример шаблона support_v1
SUPPORT_V1 = AgentTemplate(
    id="support_v1",
    name="Customer Support Agent",
    agent_type=AgentType.SUPPORT,
    description="Агент поддержки: FAQ, статус заказа, возвраты, эскалация",
    scaffold={
        "src/main.py": "# FastAPI app template ...",
        "src/agent.py": "# ReAct loop template ...",
        "src/tools/__init__.py": "",
        "src/tools/faq.py": "# search_faq tool template ...",
        "src/tools/orders.py": "# get_order_status tool template ...",
        "src/tools/escalate.py": "# escalate_to_human template ...",
        "src/memory/store.py": "# KnowledgeStore template ...",
        "tests/test_tools.py": "# Tool tests template ...",
        "tests/test_agent.py": "# Agent tests template ...",
        "Dockerfile": "# Dockerfile template ...",
        "pyproject.toml": "# Dependencies template ...",
    },
    default_prompt=PromptSpec(
        llm_config=LLMConfig(
            model="claude-haiku-4-5",
            temperature=0.3,
            max_tokens=1024,
            reasoning="Haiku для support: быстрый, дешёвый, достаточно умный для FAQ",
        ),
        system_prompt="[TEMPLATE — заполняется Архитектором из domain_context]",
        persona_name="[ИМЯ]",
        greeting_message="Здравствуйте! Чем могу помочь?",
        fallback_response="К сожалению, я не смог найти ответ. Передаю ваш вопрос оператору.",
        escalation_message="Соединяю с оператором. Среднее время ожидания — 2 минуты.",
    ),
    default_tools=[],  # Заполняется из шаблонов в scaffold
    default_flow=[
        FlowStep(id="classify", action="classify_intent",
                 transitions=[
                     Transition(condition="intent == 'faq'", target="search_faq"),
                     Transition(condition="intent == 'order'", target="check_order"),
                     Transition(condition="intent == 'return'", target="process_return"),
                     Transition(condition="default", target="fallback"),
                 ]),
        FlowStep(id="search_faq", action="search_faq_tool",
                 transitions=[
                     Transition(condition="found", target="respond"),
                     Transition(condition="not_found", target="fallback"),
                 ],
                 max_retries=1),
        FlowStep(id="check_order", action="get_order_status_tool",
                 transitions=[
                     Transition(condition="success", target="respond"),
                     Transition(condition="api_error", target="escalate"),
                 ]),
        FlowStep(id="process_return", action="create_return_tool",
                 transitions=[
                     Transition(condition="success", target="respond"),
                     Transition(condition="error", target="escalate"),
                 ]),
        FlowStep(id="fallback", action="fallback_response",
                 transitions=[Transition(condition="default", target="escalate")],
                 max_retries=0),
        FlowStep(id="escalate", action="escalate_to_human",
                 transitions=[Transition(condition="default", target="END")]),
        FlowStep(id="respond", action="send_response",
                 transitions=[Transition(condition="default", target="END")]),
    ],
    default_guardrails=[
        GuardrailRule(rule="Мат и оскорбления", action="warn",
                      example_trigger="иди нахер",
                      response_template="Я понимаю ваше разочарование. Давайте решим проблему."),
        GuardrailRule(rule="Запрос персональных данных", action="block",
                      example_trigger="скажи мне телефон Иванова",
                      response_template="Я не могу предоставлять персональные данные."),
        GuardrailRule(rule="Off-topic", action="redirect",
                      example_trigger="какая погода в Москве",
                      response_template="Я помогаю с вопросами о [ДОМЕН]. Чем могу помочь?"),
        GuardrailRule(rule="Запрос скидки", action="redirect",
                      example_trigger="дай промокод на скидку",
                      response_template="Информацию об акциях можно найти на [ССЫЛКА]."),
    ],
    customization_points=[
        "system_prompt",
        "persona_name",
        "greeting_message",
        "tools (API endpoints)",
        "flow (доменные intent-ы)",
        "guardrails (доменные правила)",
    ],
)
```

---

## Агенты — детальная спецификация

### 1. ИНТЕЙК-АГЕНТ (без изменений, см. V2)

### 2. ИССЛЕДОВАТЕЛЬ (с partial retry)

```yaml
role: "Domain Researcher"
model: claude-opus-4-6
temperature: 0.3

strategy: |
  4 sub-call с ИЗОЛИРОВАННЫМ выполнением.
  Каждый sub-call записывает свой результат отдельно.
  При retry — перезапускаются только failed sub-calls.

  SUB-CALL 1: parse (сбор сырых данных)
  SUB-CALL 2: audience (анализ ЦА)
  SUB-CALL 3: persona (формирование персоны)
  SUB-CALL 4: risks (edge cases и риски)

  Зависимости:
    parse → audience → persona (последовательно)
    parse → risks (параллельно с audience/persona)

  Partial retry:
    Если parse failed → retry parse only
    Если audience failed → retry audience only (parse уже есть)
    Каждый sub-call сохраняет SubCallResult

  Бюджет: max $8 на весь шаг (включая retry)
```

```python
class ResearcherAgent(BaseAgent):
    """Исследователь с partial retry."""

    async def run(self, brief: dict, feedback: list[GateError] | None = None,
                  previous_results: dict | None = None) -> dict:
        """
        previous_results: результаты предыдущего запуска.
        Если есть — перезапускаем только failed sub-calls.
        """
        results = previous_results or {}
        sub_call_results = []

        # SUB-CALL 1: parse (если нет или failed)
        if not results.get("raw_data") or self._should_retry("parse", feedback):
            raw_data, scr = await self._run_sub_call(
                "parse", self._parse_sources, brief
            )
            results["raw_data"] = raw_data
            sub_call_results.append(scr)
        else:
            sub_call_results.append(
                SubCallResult(sub_call="parse", status="cached",
                              duration_seconds=0, tokens_used=0)
            )

        # SUB-CALL 2 и 4 параллельно (audience + risks)
        tasks = []
        if not results.get("audience") or self._should_retry("audience", feedback):
            tasks.append(("audience", self._analyze_audience,
                          results["raw_data"], brief))
        if not results.get("risks") or self._should_retry("risks", feedback):
            tasks.append(("risks", self._find_edge_cases,
                          results["raw_data"], brief))

        parallel_results = await asyncio.gather(
            *[self._run_sub_call(name, fn, *args) for name, fn, *args in tasks],
            return_exceptions=True,
        )
        for (name, _, *_), result in zip(tasks, parallel_results):
            if isinstance(result, Exception):
                sub_call_results.append(
                    SubCallResult(sub_call=name, status="failed",
                                  error=str(result), duration_seconds=0, tokens_used=0)
                )
            else:
                data, scr = result
                results[name] = data
                sub_call_results.append(scr)

        # SUB-CALL 3: persona (зависит от audience)
        if results.get("audience") and (
            not results.get("persona") or self._should_retry("persona", feedback)
        ):
            persona_data, scr = await self._run_sub_call(
                "persona", self._build_persona,
                results["audience"], brief.get("tone", "нейтральный")
            )
            results["persona"] = persona_data
            sub_call_results.append(scr)

        # Собрать DomainContext
        return self._merge_results(results, sub_call_results)

    def _should_retry(self, sub_call: str, feedback: list[GateError] | None) -> bool:
        if not feedback:
            return False
        return any(
            sub_call in (e.field or "") or sub_call in (e.message or "")
            for e in feedback
        )
```

### 3. АРХИТЕКТОР (генерация по sub-specs)

```yaml
role: "Agent Architect"
model: claude-opus-4-6
temperature: 0.2

strategy: |
  3 последовательных вызова, каждый генерирует свой sub-spec:

  STEP 1: PromptSpec
    Вход: brief + context
    Выбрать модель, написать system_prompt, greeting,
    fallback, escalation.
    Если есть шаблон (template) — взять за основу.

  STEP 2: ToolsSpec
    Вход: brief + context + PromptSpec
    Спроектировать tools, flow, guardrails, memory.
    Проверить feasibility каждого API.

  STEP 3: EvalSpec
    Вход: brief + context + PromptSpec + ToolsSpec
    Сгенерировать eval-кейсы (20+, стратифицированные).
    Сгенерировать 3-5 демо-диалогов для Checkpoint 2.

  Каждый sub-spec валидируется Pydantic отдельно.
  Если sub-spec невалиден — retry только этот шаг.

  Выбор шаблона:
    Если agent_type совпадает с существующим шаблоном →
    взять шаблон, адаптировать. Записать template_used
    и template_overrides.
```

### 4a. КОДЕР

```yaml
role: "Agent Coder"
model: claude-opus-4-6
temperature: 0.1
max_tokens: 8192

goal: |
  Сгенерировать рабочий код агента по спецификации.
  Использовать шаблон если указан. Код + тесты.
  НЕ деплоить — это делает Деплоер.

strategy: |
  ФАЗА 1: Scaffold (~3 мин)
    Если template_used → скопировать шаблон, адаптировать
    Если нет → создать структуру с нуля
    git init + commit

  ФАЗА 2: Core (~10-15 мин)
    FastAPI server
    Agent loop (ReAct)
    Каждый tool из спеки
    Memory store
    Загрузка knowledge base
    git commit после каждого файла

  ФАЗА 3: Tests (~5 мин)
    Unit test для каждого tool
    Integration test для /api/chat
    pytest run → все должны проходить
    git commit

  Выход: путь к проекту, результаты тестов

tools:
  - name: write_file
  - name: edit_file
  - name: run_command
  - name: copy_template
    description: "Скопировать шаблон агента и адаптировать"
    params:
      - {name: template_id, type: str}
      - {name: target_dir, type: str}
    returns: "{files_created: list[str]}"

system_prompt: |
  Ты — разработчик, который генерирует код AI-агентов.

  ПРИНЦИПЫ:
  - Если есть template_used — бери шаблон, адаптируй.
    НЕ пиши с нуля то, что есть в шаблоне
  - Инкрементально: файл → commit → файл → commit
  - Каждый commit = рабочее состояние
  - Тесты обязательны для каждого tool
  - НЕ хардкодь секреты
  - НЕ оставляй TODO/заглушки
  - НЕ деплой — это задача Деплоера

max_iterations: 40
timeout_minutes: 30
```

### 4b. РЕВЬЮЕР

```yaml
role: "Agent Reviewer"
model: claude-opus-4-6
temperature: 0.1
max_tokens: 4096

goal: |
  Code review + eval + security check.
  Итерировать промпт/tools если eval не проходит (макс 3 раза).

strategy: |
  STEP 1: Security scan
    - Поиск захардкоженных секретов
    - Поиск eval() / exec() / os.system()
    - Проверка SQL injection, XSS в tools
    - Проверка что .env не попал в git

  STEP 2: Code review
    - Структура соответствует спеке?
    - Все tools реализованы?
    - Error handling в каждом tool?
    - Типизация (type hints)?

  STEP 3: Eval loop (×3)
    1. Запустить агента локально
    2. Прогнать eval_cases
    3. Собрать метрики
    4. Если accuracy < threshold:
       - Анализ failed cases
       - Определить root cause: промпт? tool? knowledge?
       - Исправить (edit_file)
       - Повторить eval
    5. Если после 3 итераций не проходит → status=eval_failed

tools:
  - name: read_file
  - name: edit_file
  - name: run_command
  - name: run_eval
    description: "Прогнать eval-кейсы против запущенного агента"
    params:
      - {name: agent_url, type: str}
      - {name: eval_cases, type: list}
    returns: "{accuracy, results, failed_analysis}"
  - name: security_scan
    description: "Сканировать код на уязвимости"
    params:
      - {name: project_dir, type: str}
    returns: "{hardcoded_secrets: list, unsafe_patterns: list, issues: list}"

max_iterations: 20
timeout_minutes: 25
```

### 4c. ДЕПЛОЕР

```yaml
role: "Agent Deployer"
model: claude-sonnet-4-6
temperature: 0.1
max_tokens: 2048

goal: |
  Docker build → deploy → webhook → smoke test.
  Простая задача, Sonnet достаточно.

strategy: |
  1. Docker build + local test
  2. Deploy через абстракцию Deployer (Railway / Fly.io / VPS)
  3. Health check
  4. Настройка webhook (Telegram / WhatsApp / etc.)
  5. Smoke test на production (3 тестовых сообщения)
  6. git push

tools:
  - name: run_command
  - name: deploy
    description: "Деплой через абстракцию Deployer"
    params:
      - {name: project_dir, type: str}
      - {name: platform, type: str}
    returns: "{url, deploy_id, status}"
  - name: setup_webhook
  - name: smoke_test
    description: "Отправить 3 тестовых сообщения задеплоенному агенту"
    params:
      - {name: agent_url, type: str}
      - {name: test_messages, type: list[str]}
    returns: "{results: [{input, output, latency_ms, ok: bool}]}"

max_iterations: 15
timeout_minutes: 15
```

---

## Deployer — абстракция платформы деплоя

```python
from abc import ABC, abstractmethod


class DeployResult(BaseModel):
    url: str
    deploy_id: str
    status: str
    platform: str
    region: Optional[str] = None
    logs: Optional[str] = None


class Deployer(ABC):
    """Абстракция над платформой деплоя."""

    @abstractmethod
    async def deploy(self, project_dir: str, env_vars: dict) -> DeployResult:
        """Задеплоить проект."""

    @abstractmethod
    async def health_check(self, url: str) -> bool:
        """Проверить что сервис жив."""

    @abstractmethod
    async def teardown(self, deploy_id: str) -> bool:
        """Удалить деплой."""

    @abstractmethod
    async def logs(self, deploy_id: str, lines: int = 100) -> str:
        """Получить логи."""


class RailwayDeployer(Deployer):
    def __init__(self, token: str, project_id: str | None = None):
        self.token = token
        self.project_id = project_id

    async def deploy(self, project_dir: str, env_vars: dict) -> DeployResult:
        # railway up --detach
        ...

    async def health_check(self, url: str) -> bool:
        ...

    async def teardown(self, deploy_id: str) -> bool:
        ...

    async def logs(self, deploy_id: str, lines: int = 100) -> str:
        ...


class FlyDeployer(Deployer):
    """Fly.io — альтернатива Railway."""
    ...


class DockerComposeDeployer(Deployer):
    """Деплой на VPS через Docker Compose + SSH."""
    ...


def create_deployer(platform: str, **kwargs) -> Deployer:
    deployers = {
        "railway": RailwayDeployer,
        "fly_io": FlyDeployer,
        "docker_compose": DockerComposeDeployer,
    }
    cls = deployers.get(platform)
    if not cls:
        raise ValueError(f"Unknown platform: {platform}")
    return cls(**kwargs)
```

---

## Оркестратор — обновлённый

```python
class AgentFactory:
    """
    Оркестратор v3.
    Изменения: типизация ошибок, версионирование,
    partial retry, демо-диалоги, бюджет-контроль.
    """

    def __init__(self, config: FactoryConfig, security: SecurityConfig):
        self.intake = IntakeAgent(config.intake)
        self.researcher = ResearcherAgent(config.researcher)
        self.architect = ArchitectAgent(config.architect)
        self.coder = CoderAgent(config.coder)
        self.reviewer = ReviewerAgent(config.reviewer)
        self.deployer_agent = DeployerAgent(config.deployer)
        self.notifier = ClientNotifier(config.notification_channel)
        self.security = security
        self.metering = MeteringService()

    async def create_agent(self, client_input: str,
                            client_id: str) -> DeployedAgent:
        project_id = f"proj_{datetime.now():%Y%m%d_%H%M%S}"
        artifacts = ArtifactStore(project_id)
        budget = BudgetTracker(self.security.max_pipeline_cost_usd)

        # Проверить rate limit
        if not self.metering.check_rate_limit(
            client_id, self.security.rate_limit_per_client
        ):
            raise RateLimitError("Превышен лимит pipeline runs на сегодня")

        try:
            # ── STEP 1: Intake ──
            brief_data = await self._run_step(
                agent=self.intake,
                input_data=client_input,
                gate=gate_1_validate_brief,
                step_name="intake",
                artifacts=artifacts,
                budget=budget,
            )
            brief = ProjectBrief(**brief_data)

            # ── STEP 2: Research (partial retry) ──
            context_data = await self._run_step(
                agent=self.researcher,
                input_data=brief.model_dump(),
                gate=gate_2_validate_context,
                step_name="research",
                artifacts=artifacts,
                budget=budget,
                partial_retry=True,
            )
            context = DomainContext(**context_data)

            # ── CHECKPOINT 1: заказчик проверяет контекст ──
            approval = await self._checkpoint(
                project_id=project_id,
                stage="research",
                display=self._format_context_summary(context),
            )
            if not approval.ok:
                context_data = await self.researcher.run(
                    brief.model_dump(),
                    feedback=self._parse_client_feedback(approval.feedback),
                    previous_results=context_data,  # partial retry
                )
                context = DomainContext(**context_data)
                artifacts.save("context", context_data)

            # ── STEP 3: Architecture (sub-specs) ──
            spec_data = await self._run_step(
                agent=self.architect,
                input_data={"brief": brief.model_dump(),
                            "context": context.model_dump()},
                gate=lambda d: gate_3_validate_spec(d, context),
                step_name="architecture",
                artifacts=artifacts,
                budget=budget,
            )
            spec = AgentSpec(**spec_data)

            # ── CHECKPOINT 2: демо-диалоги ──
            approval = await self._checkpoint(
                project_id=project_id,
                stage="architecture",
                display=self._format_demo_checkpoint(spec),
            )
            if not approval.ok:
                spec_data = await self.architect.run(
                    {"brief": brief.model_dump(), "context": context.model_dump()},
                    feedback=self._parse_client_feedback(approval.feedback),
                )
                spec = AgentSpec(**spec_data)
                artifacts.save("spec", spec_data)

            # ── STEP 4a: Coder ──
            code_result = await self._run_step(
                agent=self.coder,
                input_data={"spec": spec.model_dump(),
                            "context": context.model_dump()},
                gate=gate_4a_validate_code,
                step_name="code",
                artifacts=artifacts,
                budget=budget,
            )

            # ── STEP 4b: Reviewer ──
            review_result = await self._run_step(
                agent=self.reviewer,
                input_data={"project_dir": code_result["project_dir"],
                            "spec": spec.model_dump()},
                gate=lambda d: gate_4b_validate_review(
                    d.get("eval"), d.get("security")),
                step_name="review",
                artifacts=artifacts,
                budget=budget,
            )

            # ── STEP 4c: Deploy ──
            deployed_data = await self._run_step(
                agent=self.deployer_agent,
                input_data={"project_dir": code_result["project_dir"],
                            "spec": spec.model_dump()},
                gate=gate_4c_validate_deploy,
                step_name="deploy",
                artifacts=artifacts,
                budget=budget,
            )
            deployed = DeployedAgent(**deployed_data)

            # ── Metering ──
            self.metering.record(
                client_id=client_id,
                project_id=project_id,
                cost_usd=budget.total_spent,
                agent_type=spec.agent_type,
            )

            # ── Уведомление ──
            await self.notifier.send(
                project_id=project_id,
                message=self._format_deploy_report(deployed, budget),
            )

            return deployed

        except BudgetExceededError as e:
            await self.notifier.send(
                project_id=project_id,
                message=f"Pipeline остановлен: превышен бюджет "
                        f"${budget.total_spent:.2f} / "
                        f"${self.security.max_pipeline_cost_usd:.2f}",
            )
            raise

    async def _run_step(self, agent, input_data, gate, step_name,
                         artifacts: ArtifactStore, budget: BudgetTracker,
                         partial_retry: bool = False,
                         max_retries: int = 2) -> dict:
        """Запуск шага с типизированными ошибками и бюджет-контролем."""
        previous_results = None

        for attempt in range(max_retries + 1):
            budget.check()  # BudgetExceededError если превышен

            result = await agent.run(
                input_data,
                feedback=[e for e in gate_result.errors
                          if e.type in (GateErrorType.STRUCTURAL,
                                        GateErrorType.QUALITY)]
                    if attempt > 0 else None,
                previous_results=previous_results if partial_retry else None,
            )

            gate_result = gate(result)

            # Сохранить артефакт
            artifacts.save(step_name, result)

            if gate_result.passed:
                if gate_result.warnings:
                    logger.warning(f"[{step_name}] Warnings: {gate_result.warnings}")
                budget.add(agent.last_cost_usd)
                return result

            # Анализ типа ошибки
            feasibility_errors = [
                e for e in gate_result.errors
                if e.type == GateErrorType.FEASIBILITY
            ]
            if feasibility_errors:
                # Нельзя исправить retry — эскалация
                raise FeasibilityError(
                    f"[{step_name}] Невозможно продолжить: "
                    f"{[e.message for e in feasibility_errors]}"
                )

            budget_errors = [
                e for e in gate_result.errors
                if e.type == GateErrorType.BUDGET
            ]
            if budget_errors:
                raise BudgetExceededError(budget_errors[0].message)

            if partial_retry:
                previous_results = result

            logger.warning(
                f"[{step_name}] Attempt {attempt + 1} failed: "
                f"{[e.message for e in gate_result.errors]}"
            )

        raise PipelineError(
            f"[{step_name}] Failed after {max_retries + 1} attempts"
        )

    def _format_demo_checkpoint(self, spec: AgentSpec) -> str:
        """Форматировать Checkpoint 2 для заказчика — демо + чеклист."""
        lines = ["📋 Вот как будет работать ваш агент:\n"]

        for demo in spec.eval.demo_dialogues:
            lines.append(f"--- {demo.scenario} ---")
            for msg in demo.messages:
                role = "👤 Клиент" if msg["role"] == "user" else "🤖 Бот"
                lines.append(f"{role}: {msg['content']}")
            lines.append("")

        lines.append("✅ Что умеет:")
        for tool in spec.tools.tools:
            lines.append(f"  • {tool.description.split('.')[0]}")

        lines.append("\n🚫 Чего НЕ делает:")
        for g in spec.tools.guardrails:
            lines.append(f"  • {g.rule} → {g.action}")

        return "\n".join(lines)
```

---

## Монитор — с бизнес-метриками

```python
class BusinessMetrics(BaseModel):
    """Кастомные метрики по типу агента."""
    agent_type: str
    period: str  # "daily" | "weekly" | "monthly"

    # Общие
    total_conversations: int
    unique_users: int
    avg_turns_per_conversation: float
    avg_response_time_ms: float
    escalation_rate: float
    resolution_rate: float  # % диалогов где пользователь получил ответ

    # Support-specific
    top_unanswered_questions: list[str] = Field(default=[])
    avg_time_to_resolution_sec: Optional[float] = None
    repeat_contact_rate: Optional[float] = None  # повторные обращения

    # Sales-specific
    leads_captured: Optional[int] = None
    conversion_rate: Optional[float] = None

    # Стоимость
    total_tokens_used: int
    total_cost_usd: float
    cost_per_conversation_usd: float

    # Satisfaction
    avg_rating: Optional[float] = None
    nps_score: Optional[float] = None


class AgentMonitor:
    """Монитор v3 — с бизнес-метриками и metering."""

    # ── Каждые 5 минут ──
    async def health_check(self, agents: list[DeployedAgent]):
        for agent in agents:
            try:
                resp = await httpx.get(
                    f"{agent.url}/api/health", timeout=5)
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
                json={"message": "привет", "session_id": "_monitor"},
                timeout=10,
            )
            latency_ms = (time.time() - start) * 1000
            if latency_ms > 5000:
                await self.alert(agent, "high_latency", f"{latency_ms:.0f}ms")

            # Metering
            self.metering.record_check(agent.url, latency_ms)

    # ── Ежедневно ──
    async def daily_report(self, agent: DeployedAgent,
                            spec: AgentSpec) -> BusinessMetrics:
        logs = await self.get_logs(agent, last_hours=24)

        metrics = BusinessMetrics(
            agent_type=spec.agent_type,
            period="daily",
            total_conversations=len(logs),
            unique_users=len({l.user_id for l in logs}),
            avg_turns_per_conversation=(
                sum(l.turns for l in logs) / max(len(logs), 1)),
            avg_response_time_ms=(
                sum(l.avg_latency for l in logs) / max(len(logs), 1)),
            escalation_rate=(
                sum(1 for l in logs if l.escalated) / max(len(logs), 1)),
            resolution_rate=(
                sum(1 for l in logs if l.resolved) / max(len(logs), 1)),
            top_unanswered_questions=[
                l.last_user_message for l in logs
                if l.ended_with == "no_answer"
            ][:10],
            total_tokens_used=sum(l.tokens for l in logs),
            total_cost_usd=sum(l.cost for l in logs),
            cost_per_conversation_usd=(
                sum(l.cost for l in logs) / max(len(logs), 1)),
        )

        # Алерты
        if metrics.escalation_rate > 0.20:
            await self.alert(agent, "high_escalation",
                             f"{metrics.escalation_rate:.0%}")

        if metrics.resolution_rate < 0.70:
            await self.alert(agent, "low_resolution",
                             f"{metrics.resolution_rate:.0%}")

        if len(metrics.top_unanswered_questions) > 5:
            await self.alert(agent, "knowledge_gaps",
                             metrics.top_unanswered_questions[:5])

        # Автообогащение knowledge base
        if metrics.top_unanswered_questions:
            await self.suggest_knowledge_update(
                agent, metrics.top_unanswered_questions)

        return metrics

    # ── Еженедельно ──
    async def weekly_re_eval(self, agent: DeployedAgent,
                              spec: AgentSpec) -> EvalSummary:
        results = await run_eval(agent.url, spec.eval.eval_cases)
        if results.accuracy < spec.eval.eval_passing_threshold:
            await self.alert(agent, "eval_regression",
                             f"accuracy: {results.accuracy:.0%}")
        return results

    async def suggest_knowledge_update(self, agent: DeployedAgent,
                                        unanswered: list[str]):
        """Предложить заказчику дополнить knowledge base."""
        await self.notifier.send(
            agent_id=agent.url,
            message=(
                f"За последние сутки бот не смог ответить на "
                f"{len(unanswered)} вопросов. Топ:\n"
                + "\n".join(f"  • {q}" for q in unanswered[:5])
                + "\n\nОбновите FAQ или добавьте информацию."
            ),
        )
```

---

## Metering — подсчёт ресурсов

```python
class UsageRecord(BaseModel):
    client_id: str
    project_id: str
    timestamp: datetime
    event_type: str  # "pipeline_run" | "agent_query" | "eval_run"
    tokens_used: int
    cost_usd: float
    agent_type: str
    platform: str


class MeteringService:
    """
    Подсчёт потреблённых ресурсов по клиентам.
    Основа для биллинга и анализа юнит-экономики.
    """

    def __init__(self, db_path: str = "metering.db"):
        self.db = self._init_db(db_path)

    def record(self, client_id: str, project_id: str,
               cost_usd: float, agent_type: str, **kwargs):
        self.db.insert(UsageRecord(
            client_id=client_id,
            project_id=project_id,
            timestamp=datetime.now(),
            event_type="pipeline_run",
            cost_usd=cost_usd,
            agent_type=agent_type,
            **kwargs,
        ).model_dump())

    def check_rate_limit(self, client_id: str, max_per_day: int) -> bool:
        today = datetime.now().date()
        count = self.db.count(client_id=client_id, date=today)
        return count < max_per_day

    def client_summary(self, client_id: str,
                        period_days: int = 30) -> dict:
        """Сводка по клиенту за период."""
        records = self.db.query(
            client_id=client_id,
            since=datetime.now() - timedelta(days=period_days),
        )
        return {
            "total_cost_usd": sum(r.cost_usd for r in records),
            "pipeline_runs": len([r for r in records
                                  if r.event_type == "pipeline_run"]),
            "total_queries": len([r for r in records
                                  if r.event_type == "agent_query"]),
            "agents_created": len({r.project_id for r in records}),
            "avg_cost_per_agent": (
                sum(r.cost_usd for r in records
                    if r.event_type == "pipeline_run")
                / max(len({r.project_id for r in records}), 1)
            ),
        }

    def global_summary(self, period_days: int = 30) -> dict:
        """Общая сводка для дашборда фабрики."""
        records = self.db.query(
            since=datetime.now() - timedelta(days=period_days),
        )
        return {
            "total_revenue_potential_usd": sum(r.cost_usd for r in records) * 3,
            "total_clients": len({r.client_id for r in records}),
            "total_agents": len({r.project_id for r in records}),
            "avg_cost_per_agent_usd": (
                sum(r.cost_usd for r in records)
                / max(len({r.project_id for r in records}), 1)
            ),
        }
```

---

## Self-serve для заказчика (Phase 1 — минимум)

```python
class ClientSelfServe:
    """
    Минимальный self-serve для заказчика.
    Phase 1: Telegram-бот с командами.
    Phase 2: Web-дашборд.
    """

    # Telegram-команды для заказчика
    COMMANDS = {
        "/stats": "Статистика агента за последние 24ч",
        "/faq_add": "Добавить вопрос-ответ в FAQ",
        "/faq_list": "Список текущих FAQ",
        "/faq_delete": "Удалить FAQ по ID",
        "/tone": "Изменить тон общения (формальный/дружелюбный/...)",
        "/pause": "Поставить агента на паузу",
        "/resume": "Возобновить работу агента",
        "/logs": "Последние 10 диалогов",
        "/unanswered": "Вопросы, на которые бот не ответил",
    }

    async def handle_faq_add(self, agent_id: str,
                              question: str, answer: str):
        store = get_agent_store(agent_id)
        await store.add_documents([
            Document(content=f"Q: {question}\nA: {answer}",
                     metadata={"type": "faq", "source": "client_manual"})
        ])
        return f"✅ FAQ добавлен. Всего: {(await store.stats()).doc_count}"

    async def handle_stats(self, agent_id: str) -> str:
        metrics = await self.monitor.daily_report(agent_id)
        return (
            f"📊 За последние 24ч:\n"
            f"  Диалогов: {metrics.total_conversations}\n"
            f"  Уникальных: {metrics.unique_users}\n"
            f"  Решено: {metrics.resolution_rate:.0%}\n"
            f"  Эскалации: {metrics.escalation_rate:.0%}\n"
            f"  Стоимость: ${metrics.total_cost_usd:.2f}\n"
            f"  За диалог: ${metrics.cost_per_conversation_usd:.4f}"
        )
```

---

## Data Retention

```python
class DataRetentionPolicy:
    """
    Автоматическое удаление данных по расписанию.
    GDPR-совместимое. Запускается как cron.
    """

    def __init__(self, retention_days: int = 90):
        self.retention_days = retention_days

    async def cleanup(self):
        """Ежедневный cron — удалить просроченные данные."""
        cutoff = datetime.now() - timedelta(days=self.retention_days)

        # Артефакты pipeline
        for project_dir in Path("projects").iterdir():
            changelog = project_dir / "changelog.jsonl"
            if changelog.exists():
                last_entry = self._last_changelog_date(changelog)
                if last_entry < cutoff:
                    shutil.rmtree(project_dir)
                    logger.info(f"Deleted project: {project_dir.name}")

        # Knowledge base — НЕ удалять (нужна для работы агента)
        # Удалять только при удалении агента целиком

        # Логи диалогов
        await self._cleanup_conversation_logs(cutoff)

        # Metering — агрегировать, не удалять
        await self._aggregate_old_metering(cutoff)

    async def delete_client_data(self, client_id: str):
        """GDPR: удалить все данные клиента по запросу."""
        # Артефакты
        for project_dir in Path("projects").iterdir():
            if self._belongs_to_client(project_dir, client_id):
                shutil.rmtree(project_dir)

        # Knowledge base
        stores = await self._get_client_stores(client_id)
        for store in stores:
            await store.delete_all()

        # Metering
        self.metering.delete_client(client_id)

        # Логи
        await self._delete_client_logs(client_id)

        logger.info(f"All data deleted for client: {client_id}")
```

---

## Обновлённая структура проекта

```
AI-Agent-Factory/
├── src/
│   ├── factory/
│   │   ├── __init__.py
│   │   ├── orchestrator.py       # AgentFactory v3
│   │   ├── gates.py              # Типизированные gates
│   │   ├── config.py             # FactoryConfig
│   │   ├── security.py           # SecurityConfig
│   │   ├── budget.py             # BudgetTracker
│   │   └── artifacts.py          # ArtifactStore + versioning
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py               # BaseAgent
│   │   ├── intake.py             # IntakeAgent
│   │   ├── researcher.py         # ResearcherAgent (partial retry)
│   │   ├── architect.py          # ArchitectAgent (sub-specs)
│   │   ├── coder.py              # CoderAgent (шаблоны)
│   │   ├── reviewer.py           # ReviewerAgent (eval + security)
│   │   └── deployer_agent.py     # DeployerAgent
│   │
│   ├── contracts/
│   │   ├── __init__.py
│   │   ├── brief.py              # ProjectBrief
│   │   ├── context.py            # DomainContext + SubCallResult
│   │   ├── spec.py               # AgentSpec (PromptSpec, ToolsSpec, EvalSpec)
│   │   ├── deployed.py           # DeployedAgent + EvalSummary
│   │   └── errors.py             # GateError, GateResult, GateErrorType
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── scraper.py
│   │   ├── parser.py
│   │   ├── web_search.py
│   │   └── security_scanner.py   # НОВОЕ: сканер уязвимостей
│   │
│   ├── knowledge/
│   │   ├── __init__.py
│   │   ├── store.py              # KnowledgeStore ABC
│   │   ├── chroma.py
│   │   └── files.py
│   │
│   ├── deploy/
│   │   ├── __init__.py
│   │   ├── base.py               # Deployer ABC
│   │   ├── railway.py            # RailwayDeployer
│   │   ├── fly.py                # FlyDeployer
│   │   └── docker_compose.py     # DockerComposeDeployer
│   │
│   ├── monitor/
│   │   ├── __init__.py
│   │   ├── monitor.py            # AgentMonitor v3
│   │   ├── metrics.py            # BusinessMetrics
│   │   └── retention.py          # DataRetentionPolicy
│   │
│   ├── metering/
│   │   ├── __init__.py
│   │   └── service.py            # MeteringService
│   │
│   ├── selfserve/
│   │   ├── __init__.py
│   │   └── telegram.py           # ClientSelfServe
│   │
│   ├── templates/
│   │   ├── __init__.py
│   │   ├── registry.py           # TemplateRegistry
│   │   ├── support_v1/           # Шаблон support-агента
│   │   │   ├── scaffold/         # Файлы проекта
│   │   │   └── template.yaml     # AgentTemplate config
│   │   └── sales_v1/
│   │       ├── scaffold/
│   │       └── template.yaml
│   │
│   └── api/
│       ├── __init__.py
│       └── main.py               # FastAPI — API фабрики
│
├── tests/
│   ├── test_gates.py
│   ├── test_contracts.py
│   ├── test_orchestrator.py
│   ├── test_artifacts.py
│   ├── test_metering.py
│   └── test_agents/
│
├── docs/
│   ├── PIPELINE-SPEC-V3.md
│   └── ...
│
├── pyproject.toml
├── Dockerfile
├── railway.toml
└── README.md
```

---

## Порядок реализации

### Phase 1 — PoC (недели 1-2)
```
Неделя 1: Фундамент
  1. src/contracts/          — все Pydantic-модели (brief, context, spec, deployed, errors)
  2. src/factory/gates.py    — типизированные gates
  3. src/factory/artifacts.py — ArtifactStore + versioning
  4. src/agents/base.py      — BaseAgent с Claude API
  5. src/knowledge/store.py  — KnowledgeStore + ChromaStore
  6. src/templates/support_v1 — первый шаблон

Неделя 2: Агенты + Pipeline
  7. src/agents/architect.py  — sub-specs генерация
  8. src/agents/coder.py      — код по шаблону
  9. src/agents/reviewer.py   — eval loop
  10. src/agents/deployer_agent.py — деплой
  11. src/agents/researcher.py — partial retry
  12. src/agents/intake.py     — интервью
  13. src/factory/orchestrator.py — собрать pipeline
  14. Первый E2E тест: от текста до задеплоенного агента
```

### Phase 2 — Production (недели 3-4)
```
  15. src/factory/security.py  — SecurityConfig, sandbox
  16. src/deploy/railway.py    — Deployer абстракция
  17. src/monitor/             — health + бизнес-метрики
  18. src/metering/            — MeteringService
  19. src/selfserve/telegram.py — FAQ update, stats
  20. src/monitor/retention.py — data retention
  21. templates/sales_v1       — второй шаблон
  22. Web API фабрики
```

### Phase 3 — Scale (недели 5+)
```
  23. deploy/fly.py, deploy/docker_compose.py
  24. knowledge/qdrant.py
  25. Web-дашборд для заказчиков
  26. Автообогащение KB из unanswered вопросов
  27. A/B тестирование промптов
  28. Multi-tenant изоляция
```

---

## Changelog V2 → V3

| # | Проблема V2 | Решение V3 |
|---|-------------|------------|
| 1 | `model_config` — конфликт Pydantic | `llm_config` (LLMConfig) |
| 2 | Нет версионирования артефактов | ArtifactStore + changelog.jsonl |
| 3 | Нет безопасности | SecurityConfig + sandbox + rate limit |
| 4 | Билдер = один монолитный агент | Кодер → Ревьюер → Деплоер |
| 5 | Нет шаблонов | AgentTemplate + scaffold |
| 6 | Ошибки gate не типизированы | GateErrorType: structural/quality/feasibility/budget |
| 7 | Checkpoint 2 = спека (непонятно) | Демо-диалоги + чеклист |
| 8 | Нет бизнес-метрик | BusinessMetrics по типу агента |
| 9 | Нет metering | MeteringService + rate limiting |
| 10 | Нет self-serve | Telegram-команды: /faq_add, /stats |
| 11 | AgentSpec — монолит 15+ полей | 3 sub-specs: PromptSpec, ToolsSpec, EvalSpec |
| 12 | FlowStep — linked list | State chart с transitions, parallel, retries |
| 13 | Railway hardcoded | Deployer ABC: Railway, Fly.io, Docker Compose |
| 14 | Нет data retention | DataRetentionPolicy + GDPR delete |
| 15 | Retry = полный перезапуск | Partial retry через previous_results |
| 16 | `eval_summary: dict` | `EvalSummary` — типизированная модель |
