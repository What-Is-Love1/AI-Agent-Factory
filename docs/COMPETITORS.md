# Конкурентная разведка: AI Agent Factory

Дата: 2026-04-13

---

## 1. Ландшафт рынка

Рынок AI-агентов в 2026: **$7.8B** (рост с $5.1B в 2024). Прогноз к 2030: **$52B** (CAGR 46%).
Российский рынок ИИ к 2026: **700-900 млрд руб.**

Три категории конкурентов для AI Agent Factory:

| Категория | Описание | Примеры |
|-----------|----------|---------|
| **A. Agent Platforms** | SaaS-платформы для создания агентов (no-code/low-code) | Relevance AI, CrewAI, Lindy, Wordware, SmythOS, Dify |
| **B. No-code Builders** | Конструкторы ботов/агентов с визуальным интерфейсом | Voiceflow, Botpress, Flowise, n8n |
| **C. AI-агентства** | Ручная сборка агентов как услуга | Десятки студий, фрилансеры, консалтинг |
| **D. Российские платформы** | Enterprise-решения для РФ | Just AI, Yandex AI Studio, ГигаЧат Бизнес, MWS, Nodul |

---

## 2. Прямые конкуренты (Agent Platforms)

### Relevance AI
- **Что:** No-code платформа для бизнес-агентов. 9000+ tools, drag-and-drop builder.
- **Pricing:** Free (200 actions/мес) → Pro $19/мес → Team $234/мес → Enterprise (custom)
- **Сильные стороны:** Огромный marketplace интеграций (2000+), bring your own LLM, A/B testing
- **Слабые стороны:** Непредсказуемое потребление кредитов, сложный UI, крутая кривая обучения
- **G2:** 4.3/5
- **Целевая:** SMB и mid-market, sales/marketing команды

### CrewAI
- **Что:** Open-source фреймворк + Enterprise SaaS для мульти-агентных систем
- **Pricing:** Free (50 exec/мес) → $99/мес → Enterprise $120K/год
- **Сильные стороны:** Open-source ядро, сильное комьюнити, HIPAA/SOC2, on-premise
- **Слабые стороны:** Требует Python-навыков для кастомизации, дорогой Enterprise
- **Целевая:** Dev-teams, enterprise

### Lindy AI
- **Что:** No-code платформа для "цифровых работников". AI-звонки, email, CRM.
- **Pricing:** Free (400 кредитов) → $19.99/мес → Pro $49.99/мес → Business $299/мес
- **Сильные стороны:** 50+ шаблонов, 5000+ интеграций, Computer Use, голосовые агенты
- **Слабые стороны:** Кредитная система непредсказуема при масштабировании
- **G2:** 4.9/5 (170+ отзывов)
- **Целевая:** Соло-предприниматели, малый бизнес

### Wordware
- **Что:** Collaborative IDE для AI-агентов. Notion-like интерфейс.
- **Pricing:** Не раскрыт публично (YC, $30M seed)
- **Сильные стороны:** Loops, branching, version control — код-подобная логика без кода
- **Слабые стороны:** Ранняя стадия, мало публичных кейсов
- **ProductHunt:** #1 launch all time, 5/5 (1184 reviews)
- **Целевая:** Кросс-функциональные команды, стартапы

### SmythOS
- **Что:** Enterprise AI agent orchestration. 300K+ интеграций.
- **Pricing:** Free (public agents) → $30/мес → $2/1000 units (cloud hosting)
- **Сильные стороны:** Мульти-платформенный деплой (ChatGPT, Claude, Slack, Discord), Agent Weaver
- **Слабые стороны:** Менее зрелая документация, узкое комьюнити
- **Целевая:** E-commerce, HR, customer service

### Dify (Open Source)
- **Что:** Open-source платформа для agentic workflows + RAG
- **Pricing:** Free (self-host) → Cloud: $59/мес → Team $159/мес → Enterprise custom
- **Сильные стороны:** 180K+ разработчиков, полный RAG-пайплайн, 100+ LLM-интеграций
- **Слабые стороны:** Требует инфраструктуры для self-host, UI менее полированный
- **GitHub:** 59K+ stars
- **Целевая:** Разработчики, технические команды

---

## 3. No-code / Low-code Builders

### Voiceflow
- **Что:** Визуальный конструктор AI-ботов и агентов
- **Pricing:** Free → Pro $60/editor/мес → Team $150/editor/мес
- **Фокус:** Rapid prototyping, design-first подход
- **Слабость:** Дорого при масштабировании (кредитная система)

### Botpress
- **Что:** Open-source chatbot builder с enterprise-фичами
- **Pricing:** Open-source (self-host) → Cloud $495/мес
- **Фокус:** Production-grade infrastructure, live agent handoff
- **Слабость:** Высокий порог входа, дорогой cloud

### n8n
- **Что:** Open-source workflow automation с AI-нодами
- **Pricing:** Free (self-host) → Cloud от $24/мес
- **Фокус:** Автоматизация любых процессов, не только AI
- **Слабость:** Не специализирован на агентах, нужна настройка

---

## 4. Российские платформы

| Платформа | Тип | LLM | Деплой | Особенности |
|-----------|-----|-----|--------|-------------|
| **Just AI Agent Platform** | Enterprise | Vendor-agnostic (через Caila) | On-prem + Cloud | 30+ коннекторов, мультиагентность |
| **Yandex AI Studio** | Экосистемная | YandexGPT + DeepSeek-V3.2 | Cloud (on-prem в разработке) | No-code конструктор, RAG, Vision OCR |
| **ГигаЧат Бизнес** | Экосистемная | GigaChat | SaaS + on-prem | No-code, готовые офисные ассистенты, DLP |
| **MWS AI Agents** | Enterprise | Cotype (32B) | On-prem / Private Cloud | AutoML, autoRAG, OCR, ASR/TTS |
| **Nodul** | PLG (SMB) | Российские + зарубежные | SaaS | На базе n8n, white-label, 20+ коннекторов |
| **AgentNavigator (ЦРТ)** | Enterprise | GigaChat | On-prem | Голосовые агенты, деперсонализация, NER |
| **Veai** | Dev-tools | Свои модели | Cloud | 7 агентов для кода, 1500+ инженеров, 400M руб. инвестиций |

---

## 5. Бизнес-модели и ценообразование (рынок)

### Три доминирующих модели

**A. Agent-as-a-Service (SaaS)**
- $99-999/мес за агента или seat
- Предсказуемый доход, но revenue cap
- Подходит для стандартных агентов

**B. Outcome-based pricing**
- Плата за результат: $0.99-3 за resolved ticket, qualified lead
- Пример: $3/resolution × 70% success × 100K tickets = $2.5M/год с одного клиента
- Тренд 2026: Gartner прогнозирует 40% SaaS перейдут к 2030

**C. Agent Marketplace**
- Создатели агентов публикуют → покупатели деплоят
- Комиссия 15-30% от транзакции
- Anthropic MCP Marketplace, Salesforce AgentForce

### Стоимость разработки агента (рынок)
- Простой (FAQ-бот): $20-35K
- Средний (multi-step workflow): $40-70K
- Сложный (автономный с tools): $80-120K
- Enterprise (мульти-агент): $100-200K+

### Ключевая статистика
- Вертикальные стартапы достигают $1M ARR за 9 мес (vs 16 для горизонтальных)
- Net revenue retention: 145% (вертикальные) vs 112% (горизонтальные)
- 12-месячное окно first-mover advantage для накопления данных

---

## 6. AI Agent Factory vs конкуренты: позиционирование

### Наша ниша (гипотеза)
Мы НЕ конкурируем с Relevance AI / Lindy / Dify напрямую. Они дают инструменты — клиент строит сам.
Мы НЕ агентство — не делаем вручную за $50-200K.

**Мы = автоматизированная фабрика.** AI-агенты строят других AI-агентов.

### Конкурентная матрица

| Параметр | Relevance AI | CrewAI | AI-агентство | AI Agent Factory (мы) |
|----------|-------------|--------|-------------|----------------------|
| Кто строит агента | Клиент сам | Клиент + devs | Люди (дорого) | AI-агенты (автоматизированно) |
| Время создания | Часы-дни | Дни-недели | Недели | **1-4 часа** |
| Стоимость создания | $19-234/мес + время | $99-120K/год + devs | $20-200K | **$1-5K setup + подписка** |
| Кастомизация | Высокая (DIY) | Высокая (код) | Максимальная | Средняя→Высокая |
| Нужны навыки | Средние | Python | Нет | **Нет** |
| Самообучение | Нет | Нет | Нет | **Да (Справочная)** |

### Gaps / возможности
1. **Outcome-based pricing** — конкуренты боятся, мы можем использовать как преимущество
2. **Вертикальная специализация** — начать с 1-2 ниш (sales + support), не распыляться
3. **Российский рынок** — enterprise-платформы дорогие и закрытые, SMB-решений мало
4. **Справочная как moat** — каждый проект обогащает базу, конкурентам нечем ответить

### Риски
1. CrewAI/Dify могут добавить "auto-build" фичу — они уже close
2. Российские экосистемы (Яндекс, Сбер) могут задавить масштабом
3. Качество автогенерации — если агенты плохие, модель не взлетит
4. Outcome-based требует доверия клиента и прозрачных метрик

---

## 7. Источники

- [Relevance AI Pricing](https://relevanceai.com/pricing)
- [CrewAI Pricing](https://www.lindy.ai/blog/crew-ai-pricing)
- [Lindy AI Review](https://www.lindy.ai/pricing)
- [Wordware — ProductHunt](https://www.producthunt.com/products/wordware)
- [SmythOS](https://smythos.com/pricing/)
- [Dify](https://dify.ai/pricing)
- [Voiceflow Pricing](https://www.ringly.io/blog/voiceflow-pricing)
- [Botpress vs Voiceflow](https://chatimize.com/botpress-vs-voiceflow/)
- [Just AI — сравнение российских платформ](https://just-ai.com/blog/sravnenie-rossijskih-platform-dlya-sozdaniya-ai-agentov)
- [Veai — Forbes](https://www.forbes.ru/tekhnologii/552987-zakodirovan-s-umom-vendor-platformy-ii-agentov-veai-privlek-400-mln-rublej)
- [AI Agent Market $52B](https://www.aimagicx.com/blog/ai-agent-market-52-billion-business-model-2026)
- [AI Agency Pricing Guide](https://digitalagencynetwork.com/ai-agency-pricing/)
- [AI Agent Development Cost](https://www.azilen.com/blog/ai-agent-development-cost/)
- [Chargebee: Pricing AI Agents Playbook](https://www.chargebee.com/blog/pricing-ai-agents-playbook/)
