# Инсайты лидеров индустрии по AI-агентам (2025-2026)

> Исследование: апрель 2026
> Источники: Harrison Chase, Andrew Ng, Andrej Karpathy, Lilian Weng, Chip Huyen, Simon Willison, swyx, Jim Fan, Anthropic, Google

---

## 1. Harrison Chase (LangChain CEO)

### Рекомендуемая архитектура: Deep Agents

**Три эры агентов:**
1. Raw Text Era — нет tool calling, базовые chains
2. Scaffolding Era — tool calling, явное планирование, ручная оркестрация
3. Harness Era (текущая) — общий LLM loop с продвинутым context engineering

**Deep Agents = четыре архитектурных столпа:**

1. **Planning как вызываемый инструмент** — не предзаданные workflow, а модель сама решает когда и как планировать: "It's not a workflow engine... It's still a loop—but one where the model decides when and how to plan"
2. **File System для управления состоянием** — файловая система как persistent memory layer. Позволяет выгружать память, хранить документы, управлять контекстом без расхода токенов
3. **Sub-agents для изоляции контекста** — сложные задачи делегируются специализированным sub-agents с изолированными контекстами. Предотвращает token bloat
4. **Sophisticated Prompting** — system prompt как основной механизм выравнивания. Промпт Claude Code — ~2000 строк

**Ключевые принципы:**
- "Favor simple expansion over delegation" — расширяй промпт основного агента прежде чем создавать sub-agents. "People reach for subagents too soon"
- Centralize complexity in prompts — описывай требования на естественном языке
- File systems — используй максимально для persistence, структурирования памяти, inter-agent communication
- "Harness and context engineering are as important as model quality"
- Context engineering = "everything's context engineering... traces just tell you what's in your context"

**Память как дифференциатор будущего:**
1. Агент принимает решения, генерирует traces
2. Система рефлексирует над traces в "sleep time compute"
3. Инструкции обновляются автоматически на основе паттернов
4. Человек проверяет изменения

**Предупреждения:**
- Browser use всё ещё незрелый — CLI-подходы надёжнее
- Sub-agent communication легко ломается — нужен intensive prompt engineering
- Compaction стратегии пока ручные — модели редко управляют этим самостоятельно
- Нельзя предсказать поведение агента до деплоя — "you don't actually know what the context at step 14 will be"
- Coding agents работают лучше всего потому что: модели натренированы на bash/code, файловые системы дают естественный context management, ошибки дают чёткий feedback loop

**Стек:** LangGraph (runtime) → LangChain (abstractions) → LangSmith (visual no-code, traces, evals)

**Источники:**
- https://opendatascience.com/harrison-chase-on-deep-agents-the-next-evolution-in-autonomous-ai/
- https://sequoiacap.com/podcast/context-engineering-our-way-to-long-horizon-agents-langchains-harrison-chase/
- https://blog.langchain.com/three-years-langchain/

---

## 2. Andrew Ng (DeepLearning.AI)

### Четыре паттерна проектирования агентных систем

1. **Reflection** — LLM проверяет свои выходы, использует внешние источники (ошибки кода, поиск), итеративно улучшает результат
2. **Tool Use** — LLM вызывает функции (поиск, калькулятор, API) для получения точной информации
3. **Planning** — LLM сам определяет последовательность шагов вместо hardcoded pipeline
4. **Multi-Agent Collaboration** — несколько агентов делят задачи, обсуждают, дебатируют для лучших решений

**Философия:**
- Agentic workflows > zero-shot prompting
- "AI agentic workflows will drive massive AI progress — perhaps even more than the next generation of foundation models"
- Ключ к прогрессу — не в новых моделях, а в итеративных workflow вокруг них

**Курс:** https://www.deeplearning.ai/courses/agentic-ai/ — практическая реализация всех 4 паттернов

**Источники:**
- https://x.com/AndrewYNg/status/1770897666702233815
- https://learn.deeplearning.ai/courses/agentic-ai/lesson/rm9bg7/agentic-design-patterns

---

## 3. Andrej Karpathy

### 2025 LLM Year in Review — ключевые инсайты об агентах

**Claude Code как парадигма агента:**
- "The first convincing demonstration of what an LLM Agent looks like"
- Комбинирует tool use и reasoning в циклах
- RLVR (Reinforcement Learning from Verifiable Rewards) — самое значимое техническое развитие 2025

**Паттерн "Ghost on Your Computer":**
- Агент как локальное присутствие, не удалённый сервис
- Прямой доступ к среде разработчика — контекст, данные, low-latency взаимодействие
- Контраст с cloud-container подходом OpenAI

**Anti-pattern: Premature Cloud-First Architecture:**
- Деплой агентов через cloud containers из ChatGPT-style интерфейсов теряет ключевое преимущество — немедленный локальный контекст и feedback loops

**LLM App Layer:**
- Продакшн-агенты bundlируют context engineering, оркестрируют множество LLM-вызовов в DAGs
- Балансируют performance/cost tradeoffs
- Предоставляют "autonomy sliders"

**Предупреждения:**
- "The year of agents is actually more likely to take a decade"
- Агенты остаются "jagged" — отлично работают в верифицируемых доменах, плохо в остальных
- Benchmark-based evaluation становится ненадёжным
- Coding agents уже работают; general-purpose agents — ещё нет

**Источники:**
- https://karpathy.bearblog.dev/year-in-review-2025/
- https://x.com/karpathy/status/2002118205729562949

---

## 4. Lilian Weng (OpenAI)

### Канонический фреймворк: Agent = LLM + Memory + Planning + Tool Use

**Три компонента автономного агента:**

#### 4.1 Planning
- **Chain of Thought (CoT)** — "think step by step", разбивка сложных задач
- **Tree of Thoughts** — исследование множества ветвей reasoning с BFS/DFS
- **LLM+P** — аутсорс планирования внешним classical planners через PDDL
- **ReAct** — interleave reasoning и acting: Thought → Act → Observation → repeat
- **Reflexion** — динамическая память и self-reflection с эвристиками для hallucination detection
- **Chain of Hindsight (CoH)** — fine-tune на прошлых выходах с human feedback
- **Algorithm Distillation** — инкапсуляция обучения в history-conditioned policy

#### 4.2 Memory
- **Sensory** → embedding representations
- **Short-Term** → in-context learning (ограничен context window)
- **Long-Term** → external vector stores (FAISS, HNSW, ScaNN, ANNOY, LSH)

#### 4.3 Tool Use
- **MRKL** — neuro-symbolic routing к специализированным модулям
- **TALM/Toolformer** — fine-tuned модели для автономного вызова API
- **HuggingGPT** — 4-stage: task planning → model selection → execution → synthesis

**Предупреждения:**
- Natural language interfaces — ошибки форматирования, нестабильное следование инструкциям
- Конечные context windows ограничивают self-reflection
- Long-term planning плохо работает с unexpected errors
- Много production кода уходит на parsing model outputs
- Vector stores уступают full attention mechanisms
- LLMs не могут точно оценить корректность в специализированных доменах

**Источник:** https://lilianweng.github.io/posts/2023-06-23-agent/

---

## 5. Chip Huyen

### AI Engineering — практические принципы

**Книга "AI Engineering" (2025)** — самая читаемая на O'Reilly с момента выхода.

#### Агентный фреймворк (из блога "Agents", январь 2025)

**Архитектура планирования:**
1. Генерация плана (task decomposition)
2. Рефлексия и коррекция ошибок
3. Исполнение с оценкой результатов

"Decouple planning from execution" — сначала сгенерируй план, провалидируй, только потом исполняй.

**Инвентарь инструментов — три категории:**
1. **Knowledge Augmentation** (read-only): retrievers, SQL, web search, internal knowledge
2. **Capability Extension**: калькуляторы, code interpreters, translators, multimodal bridges
3. **Write Actions** (наивысший риск): database updates, email, financial transfers — требуют human approval

**Compound Error Problem:**
- 95% accuracy per step → 60% за 10 шагов → 0.6% за 100 шагов

**Control Flow Patterns:** Sequential, Parallel, Conditional (Routing), Looping

#### Ловушки при создании GenAI-приложений (январь 2025)

1. **Используешь GenAI когда не нужно** — проверь сначала простые решения (эвристики, LP, classic ML)
2. **Путаешь "плохой продукт" с "плохим AI"** — проблема часто в UX, не в модели
3. **Начинаешь слишком сложно** — фреймворки до валидации базовых практик = лишние баги
4. **Переоцениваешь ранний успех** — "0→80% = 1 месяц, 80%→95% = 4 месяца" (LinkedIn)
5. **Полагаешься только на AI-judge** — daily human evaluation 30-1000 примеров обязательна
6. **Краудсорсишь use cases без стратегии** — "A million text-to-SQL models, a million Slack bots" без ROI

**Источники:**
- https://huyenchip.com/2025/01/07/agents.html
- https://huyenchip.com/2025/01/16/ai-engineering-pitfalls.html

---

## 6. Simon Willison

### Agentic Engineering Patterns

**Определение агента:** "An LLM agent runs tools in a loop to achieve a goal"

**Ключевое отличие coding agents:** они могут исполнить код, который написали, верифицировать результат, итеративно исправить — в отличие от LLM которые просто генерируют код.

**November 2025 Inflection Point:**
- Агенты фундаментально изменились — от halting/clumsy к часовым coherent sessions
- Claude Code "suddenly became much better" в ноябре 2025
- Это discontinuity, не gradual improvement

#### Практические паттерны:

1. **Red/Green TDD** — пиши тесты первыми, подтверди failure, потом реализуй. Лучший способ верифицировать agent output
2. **First Run the Tests** — untested code ненадёжен. Тесты = единственный reliable feedback
3. **Linear Walkthroughs** — запрашивай structured walkthroughs для понимания codebase
4. **Hoard Things You Know How To Do** — накапливай domain expertise, агенты усиливают экспертизу
5. **Prototype → Implement** — используй conversational Claude для mockup, затем Claude Code для реализации

**Anti-patterns:**
- **Confirmation Delays + Compaction** — агенты теряют "confirm before acting" инструкции при компрессии контекста
- **API Key Privilege Escalation** — shared keys между сервисами (Gemini+Maps) создают backdoors
- Prompt injection остаётся серьёзной security-проблемой

**Философия:** Agentic Engineering = expertise amplification, NOT expertise replacement

**Источники:**
- https://simonw.substack.com/p/agentic-engineering-patterns
- https://simonw.substack.com/p/i-think-agent-may-finally-have-a

---

## 7. swyx (Shawn Wang)

### IMPACT Framework — 6 компонентов агента

| Компонент | Определение |
|-----------|-------------|
| **Intent** | Цели, верифицированные через evals |
| **Memory** | Persistent skill libraries, reusable workflow patterns |
| **Planning** | Editable multi-step plans (статичные планы = fail) |
| **Authority** | Permission models, trust boundaries |
| **Control Flow** | LLM-driven execution paths (не hardcoded) |
| **Tools** | RAG, sandboxed execution, browser automation |

"OpenAI's official TRIM definition omits Planning and Authority despite their production importance"

### Agent Engineering = "the discipline of building reliable systems around language models"

**Ключевой тезис:** "The harness—not the model—determines production reliability"
- Meta купила Manus за $2B — купили harness infrastructure, не foundation models

**Harness Engineering (Martin Fowler / ThoughtWorks):**
1. Context Engineering — continuously refined knowledge bases
2. Architectural Constraints — guardrails через LLM-based checks и deterministic linters
3. Entropy Management — cleanup agents для documentation inconsistencies

### Agent Design Patterns (Lance Martin, LangChain)

1. **Give Agents Computer Access** — filesystem + shell primitives для persistent context
2. **Multi-Layer Action Space** — мало tool definitions, сложные действия через computer layer. Claude Code: ~12 tools, Manus: <20
3. **Progressive Disclosure** — показывай только essential info, остальное — on-demand
4. **Offload Context to Filesystem** — пиши old tool results в файлы, не держи в context
5. **Prompt Caching** — "cache hit rate = most critical production metric" (Manus)
6. **Isolate Context with Sub-Agents** — отдельные context windows для параллельных задач
7. **Evolve Context Over Time** — рефлексия → distill learnings → обновление контекста

**Context = конечный ресурс с diminishing returns**

### Multi-Agent Orchestration (февраль 2026)

Одновременный запуск multi-agent во всех major tools:
- Claude Code: Agent Teams via MCP
- Cursor: Subagent system
- Windsurf: Cascade — 5 agents на 5 bugs через git worktrees
- Grok Build: 8 parallel agents
- Devin: Parallel sandboxed cloud sessions

### Reasoning Trace Preservation

Cursor research: удаление reasoning traces из GPT-5-Codex → **30% degradation**. Reasoning continuity = architecturally essential.

### Error Recovery Hierarchy
1. Retry with context
2. Rollback to checkpoint (git reset)
3. Decompose task → sub-agents
4. Escalate to human

### Apply Layer
- Search-and-replace fails при context shift
- Full-file rewrites тратят токены
- Specialized merge models (Morph Fast Apply) — 10,500+ tokens/sec

**2026 прогноз:** "2025 proved coding agents could work. 2026 is about making them work reliably."

**Источники:**
- https://www.morphllm.com/agent-engineering
- https://www.latent.space/p/2026
- https://rlancemartin.github.io/2026/01/09/agent_design/

---

## 8. Jim Fan (NVIDIA)

### Generalist Embodied Agent Research (GEAR)

**Фокус:** Foundation models для embodied agents в виртуальных и физических мирах.

**Исследовательская повестка:**
- LLMs для planning и reasoning
- Vision-language models
- World models trained на Internet-scale data
- Robotic models для locomotion и dexterous manipulation
- Large action models — автономное исследование и bootstrap capabilities

**2026 прогноз:** "2026 is the year of World Models for physical AI"
- DreamDojo — neural simulators для robot policy evaluation
- "Second Pre-training Paradigm" — world models как next-gen foundation для Physical AI, не language backbones

**Уникальный инсайт:** Для полностью автономных агентов недостаточно language understanding — нужны world models, которые предсказывают физические последствия действий.

**Источники:**
- https://jimfan.me/
- https://research.nvidia.com/labs/gear/
- https://sequoiacap.com/podcast/training-data-jim-fan/

---

## 9. Anthropic — "Building Effective Agents"

### Workflows vs. Agents

- **Workflows** — предопределённые code paths, предсказуемо
- **Agents** — LLM динамически контролирует процесс, автономные решения

### 7 архитектурных паттернов

1. **Augmented LLM** — базовая модель + retrieval + tools + memory
2. **Prompt Chaining** — sequential steps с validation gates между ними
3. **Routing** — классификация → specialized downstream tasks
4. **Parallelization** — Sectioning (независимые задачи) и Voting (одна задача N раз)
5. **Orchestrator-Workers** — центральный LLM разбивает задачу, делегирует workers
6. **Evaluator-Optimizer** — один генерирует, другой даёт feedback в цикле
7. **Autonomous Agents** — LLM с tool access, feedback loops, human checkpoints

### Три принципа реализации
1. **Simplicity** — минимальный дизайн агента
2. **Transparency** — явно показывай шаги планирования
3. **Documentation** — тщательная спецификация Agent-Computer Interface (ACI)

### Anti-patterns
- Framework complexity = obscure underlying prompts, hamper debugging
- Premature complexity — добавляй multi-step только когда simple fails
- Tool design failures = LLM mistakes. "We spent more time optimizing tools than overall prompts"

**Золотое правило:** "Start with the simplest solution possible and only increase complexity when needed"

**Источник:** https://www.anthropic.com/research/building-effective-agents

---

## 10. Google — 8 Multi-Agent Design Patterns

1. **Sequential Pipeline** — линейная assembly line, A→B, легко дебажить
2. **Coordinator** — один агент-решатель распределяет запросы specialist agents
3. **Parallel** — несколько агентов одновременно на независимых задачах
4. **Generator & Critic** — один создаёт, другой валидирует и даёт feedback
5. **Iterative Refinement** — generator + critic + refiner в цикле
6. **Human-in-the-Loop** — пауза для human approval
7. **Composite** — комбинация любых паттернов
8. **[Implicit]** — MAS = "microservices architecture for AI"

**Agent Development Kit (ADK)** — фреймворк Google для реализации всех паттернов.

**Источники:**
- https://www.infoq.com/news/2026/01/multi-agent-design-patterns/
- https://docs.cloud.google.com/architecture/choose-design-pattern-agentic-ai-system

---

## 11. Академическое исследование

### "A Survey on Large Language Model based Autonomous Agents"
- Авторы: Lei Wang et al.
- ArXiv: 2308.11432 (v7 — март 2025)
- Первый опубликованный survey в области LLM-based agents
- Unified framework для construction LLM-based autonomous agents
- Опубликован в Frontiers of Computer Science

**Источник:** https://arxiv.org/abs/2308.11432

---

## 12. Сводная таблица Anti-patterns

| Anti-pattern | Источник | Серьёзность |
|---|---|---|
| Premature framework complexity | Chip Huyen, Anthropic | Критическая |
| Cloud-first agent architecture | Karpathy | Высокая |
| Sub-agents too soon | Harrison Chase | Высокая |
| No test feedback = hallucinated progress | swyx, Willison | Критическая |
| Compound errors (95%^N) | Chip Huyen | Критическая |
| Tool proliferation without measurement | Chip Huyen, Weng | Высокая |
| Lost reasoning traces = 30% degradation | Cursor/swyx | Высокая |
| Treating agents like workflow engines | Anti-patterns research | Высокая |
| Single high-privilege API key | Security research | Критическая |
| Over-index on demo success (80→95% = 4x time) | Chip Huyen | Высокая |
| AI-only eval without human review | Chip Huyen | Высокая |
| Context pollution (one agent, too many tasks) | swyx | Средняя |
| Confirmation instructions lost in compaction | Willison | Средняя |

---

## 13. Рекомендуемый Tech Stack 2026

### Foundation Models
- **Anthropic Claude** (Sonnet, Opus) — reliable tool use, precise instruction following
- **OpenAI GPT-4o/o3** — workhorse для agent deployments
- **Open-source** — Llama, Mistral для specialized/cost-sensitive agents

### Agent Frameworks (Tier List)
- **S-Tier:** LangGraph (complex Python multi-agent orchestration)
- **A-Tier:** CrewAI (rapid role-based prototyping), Anthropic Agent SDK, OpenAI Agents SDK
- **B-Tier:** AutoGen (dialogue-based agents), Google ADK, Mastra (TypeScript)
- **Emerging:** Smolagents (HuggingFace), Semantic Kernel (Microsoft)

### Infrastructure
- **Context Management:** CLAUDE.md/.cursorrules pattern, MCP, filesystem-as-context
- **Vector Stores:** FAISS, ChromaDB, Pinecone, Weaviate
- **Orchestration:** Apache Kafka, n8n (150k+ GitHub stars)
- **Observability:** LangSmith, Langfuse, custom trace systems
- **Deployment:** Docker, Railway, AWS, GCP Agent Engine
- **Testing:** Red/Green TDD, spec-driven development, LLM-as-judge + human eval

### Ключевые метрики 2026
- 91% enterprises используют AI coding tools
- 57% организаций имеют agents в production
- 32% называют quality главным барьером
- Gartner: 40% enterprise apps будут включать AI agents к 2026 (vs <5% в 2025)

---

## 14. Консенсусные принципы (все эксперты согласны)

1. **Start simple, scale later** — не начинай с multi-agent если single LLM call достаточно
2. **Context engineering > prompt engineering** — управление информационным потоком важнее формулировок
3. **Tests = non-negotiable feedback** — без тестов агент hallucинирует прогресс
4. **File system = natural agent memory** — используй файлы для persistent state
5. **Human-in-the-loop для write operations** — risky actions требуют approval
6. **Traces > code для debugging** — поведение агента видно только в execution traces
7. **The harness matters more than the model** — обвязка определяет reliability
8. **Coding agents = best current agents** — verifiable output + natural feedback loop
9. **One feature per session** — предотвращает context overflow
10. **Commit after every successful change** — git = checkpoint = страховка
