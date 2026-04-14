# Industry Agent Patterns & Best Practices (2025-2026)
## Comprehensive Research from Major Companies

---

## 1. ANTHROPIC

### Source Documents
- [Building Effective AI Agents](https://www.anthropic.com/research/building-effective-agents)
- [Effective Context Engineering for AI Agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [Writing Effective Tools for AI Agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- [Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [Effective Harnesses for Long-Running Agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- [How We Built Our Multi-Agent Research System](https://www.anthropic.com/engineering/multi-agent-research-system)

### Core Architectural Distinction
Anthropic categorizes agentic systems into two types:
1. **Workflows** — systems where LLMs and tools are orchestrated through predefined code paths
2. **Agents** — systems where LLMs dynamically direct their own processes and tool usage

The fundamental difference is control — workflows follow predetermined routes; agents make real-time decisions.

**Key principle: "Implement simplicity first."** Optimize single LLM calls with retrieval and in-context examples BEFORE considering agentic patterns. Complexity is justified only by demonstrable performance improvements measured through evaluation.

### Workflow Patterns (5 patterns)

**1. Prompt Chaining**
- Sequential steps where each LLM call processes previous output
- Includes programmatic "gates" — checkpoints verifying correctness
- Best for: Fixed subtasks prioritizing accuracy over speed

**2. Routing**
- Classifies inputs and directs them to specialized downstream tasks
- Enables separation of concerns
- Example: Route simple queries to Haiku (cheap), complex to Sonnet (smart)

**3. Parallelization**
- Two variations: **Sectioning** (independent subtasks) and **Voting** (same task multiple times)
- Best for: Speed optimization and confidence building

**4. Orchestrator-Workers**
- Central LLM dynamically breaks tasks, delegates to workers, synthesizes results
- Key distinction from parallelization: subtasks NOT pre-defined
- Best for: Complex, variable problem spaces (multi-file code changes)

**5. Evaluator-Optimizer**
- One LLM generates, another evaluates in a loop
- Best for: Iterative refinement with clear evaluation criteria

### Autonomous Agent Pattern
- LLMs using tools based on environmental feedback in a loop
- Critical: Ground truth from environment at each step, human feedback checkpoints, stopping conditions
- Higher cost/latency traded for autonomy

### Multi-Agent Architecture (from their production system)
- **Orchestrator-Worker pattern**: Lead agent coordinates specialized subagents in parallel
- Lead agent with Claude Opus, subagents with Claude Sonnet — outperformed single-agent Opus by 90.2%
- Parallel subagent spawning cuts research time by up to 90%
- Resource scaling: 1 agent for simple queries (3-10 tool calls), 2-4 for comparisons, 10+ for complex research
- Token usage explains 80% of performance variance; multi-agent uses ~15x more tokens

### Tool Design Best Practices
- Invest effort in tool engineering equivalent to HCI design
- Include example usage, edge cases, input format requirements, clear boundaries
- Write descriptions as if for a junior developer
- "Poka-yoke" tools — modify arguments to prevent mistakes
- Use clear hierarchical naming (`asana_search`, `jira_search`)
- Return only high-signal, contextually relevant information
- Replace UUIDs with human-readable identifiers — dramatically improves precision
- Implement `response_format` enum (DETAILED/CONCISE) for verbosity control
- Consolidate related operations: `get_customer_context` instead of 3 separate tools
- Token limit for responses (default 25K tokens for Claude Code)

### Context Engineering
- "Find the smallest set of high-signal tokens that maximize the likelihood of desired outcome"
- System prompt at "right altitude" — not too vague, not too rigid
- Minimize tool set bloat — if humans can't pick, neither can agents
- Few-shot examples > lists of edge cases ("pictures worth a thousand words")
- **Just-in-Time retrieval**: maintain lightweight identifiers, load at runtime
- **Compaction**: summarize conversations near context limits, preserve decisions
- **Structured note-taking**: agent maintains persistent notes outside context window
- **Sub-agent architectures**: delegate focused tasks, return condensed summaries (1-2K tokens)

### Evaluation Best Practices
- **Single-turn vs Multi-turn evals**: agents need multi-turn, mistakes compound
- **Grader types**: Code-based (fast, reproducible), Model-based (nuanced), Human (gold standard)
- **Metrics**: pass@k (can agent succeed eventually?), pass^k (consistently reliable?)
- Start with 20-50 tasks from real failures
- Grade outcomes, not paths — "models find valid unanticipated approaches"
- Build partial credit for multi-component tasks
- Test both when behaviors SHOULD and SHOULD NOT occur
- Monitor eval saturation — refresh with harder tasks when approaching 100%

### Common Mistakes Anthropic Warns About
- Framework abstraction layers obscuring underlying prompts and responses
- Adding complexity unnecessarily before measuring improvement
- Rigid path checking in evaluations
- Context pollution — assuming larger context windows eliminate relevance concerns
- Aggressive compaction losing critical context
- Wrapping every API endpoint as a tool without considering agent affordances
- Returning ALL data and forcing agents to filter token-by-token

---

## 2. OPENAI

### Source Documents
- [A Practical Guide to Building Agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/)
- [OpenAI Agents SDK Documentation](https://openai.github.io/openai-agents-python/)
- [Building Agents (Developer Track)](https://developers.openai.com/tracks/building-agents)
- [OpenAI for Developers in 2025](https://developers.openai.com/blog/openai-for-developers-2025)

### Agent Definition
An AI agent = instructions (what it should do) + guardrails (what it should not do) + tools (what it can do), taking action on user's behalf.

### Agents SDK — 3 Core Primitives
1. **Agents** — LLMs with instructions and tools
2. **Handoffs** — agents delegating to other agents
3. **Guardrails** — input/output validation mechanisms

### Orchestration Patterns

**Manager Pattern**
- Central LLM orchestrates specialized agents through tool calls
- Manager intelligently delegates tasks to right agent at right time

**Decentralized (Handoff) Pattern**
- Agents hand off workflow execution to one another
- One-way transfer, SDK immediately starts execution on new agent
- Particularly useful when agents specialize in distinct areas

### Guardrails Architecture
- **Input guardrails**: validate before execution
- **Output guardrails**: validate after execution
- **Tool guardrails**: run on every custom function-tool invocation
- Multiple specialized guardrails create layered defense
- Work across managers, handoffs, and delegated specialists

### Tool Use
- Function tools with automatic schema generation via Python type hints
- Pydantic-powered validation
- MCP server tool calling (unified with function tools)
- Agents themselves can be used as callable tools

### State Management
- **Sessions**: persistent memory across agent runs
- Multiple backends: SQLAlchemy, SQLite, Redis, encrypted variants
- Built-in human-in-the-loop mechanisms

### Tracing & Observability
- Built-in tracing for visualizing, debugging, monitoring workflows
- Supports evaluation, fine-tuning, and distillation tools

### Development Best Practices
- Start with most capable model (GPT-4) to establish baselines
- Later use smaller models for simpler tasks (cost optimization)
- Python-first design using native features for orchestration
- Balance features vs simplicity — "enough to be worth using, few enough to learn quickly"

### Standards & Interoperability
- **AGENTS.md** spec for agent description
- **MCP** (Model Context Protocol) support
- Provider-agnostic — documented paths for non-OpenAI models
- AAIF (Agentic AI Foundation) participation

---

## 3. GOOGLE / GOOGLE CLOUD

### Source Documents
- [Google Agents Whitepaper (54 pages, November 2025)](https://services.google.com/fh/files/misc/agents_companion_whitepaper.pdf)
- [Google Agents Companion Vol.2 (76 pages, May 2025)](https://www.marktechpost.com/2025/05/06/google-releases-76-page-whitepaper-on-ai-agents/)
- [Building Scalable AI Agents: Design Patterns with Agent Engine](https://cloud.google.com/blog/topics/partners/building-scalable-ai-agents-design-patterns-with-agent-engine-on-google-cloud)
- [Agentic AI Architecture Guides](https://docs.google.com/architecture/agentic-ai-overview)
- [Multi-Agent AI System Reference Architecture](https://docs.google.com/architecture/multiagent-ai-system)
- [Choose Design Pattern for Agentic AI](https://docs.google.com/architecture/choose-design-pattern-agentic-ai-system)

### Agent Architecture Components (8 layers)
1. Frontend framework
2. Agent development framework
3. Agent tools
4. Agent memory
5. Agent design patterns
6. Agent runtime
7. AI models
8. Model runtime

### Cognitive Architectures
- **ReAct** — combines reasoning and acting iteratively
- **Chain of Thought (CoT)** — step-by-step reasoning
- **Tree of Thought (ToT)** — explores multiple reasoning pathways simultaneously

### Key Platform Components
- **Agent Development Kit (ADK)** — visual environment for building agents
- **Agent Garden** — centralized hub for managing agent performance
- **Agent Designer** — low-code visual designer (Preview)
- **Agent Engine** — runtime with sessions and memory (GA)
- **Agent-to-Agent (A2A) protocol** — standardized inter-agent communication

### Memory Management
- Agent Engine Sessions — now Generally Available
- Memory Bank — persistent memory across sessions (GA)
- Code execution in isolated sandbox environments

### Security
- VPC Service Controls for data exfiltration prevention
- Customer-Managed Encryption Keys (CMEK)
- Zero Trust framework for securing self-hosted agents and MCP servers

### Multi-Agent Architecture
- Specialized agents collaboratively execute discrete tasks
- Orchestrator built with ADK + A2A framework
- Emphasis on shift toward multi-agent architectures for complex systems

---

## 4. LANGCHAIN / LANGGRAPH

### Source Documents
- [Building LangGraph: Designing an Agent Runtime from First Principles](https://blog.langchain.com/building-langgraph/)
- [LangChain and LangGraph Reach v1.0](https://blog.langchain.com/langchain-langgraph-1dot0/)
- [Benchmarking Multi-Agent Architectures](https://blog.langchain.com/benchmarking-multi-agent-architectures/)

### Core Design Principles
1. **Minimal Assumptions** — fewer assumptions = better longevity as AI evolves
2. **Code-Like Developer Experience** — framework should feel like regular code

### Architecture: BSP/Pregel Algorithm
- Deterministic concurrency without data races
- Full support for cyclic computation graphs (essential for agent loops)
- Independent state copies during parallel node execution
- Runtime-SDK separation for independent evolution

### State Management (Channel-Based)
- Channels store data with versioning (monotonically increasing strings)
- Nodes subscribe to channels and execute on change
- Updates apply deterministically, eliminating race conditions
- State changes isolated per parallel execution, then merged

### 6 Core Production Features
1. **Parallelization** — safe concurrent execution with isolated state
2. **Streaming** — multiple modes (values, updates, messages, tasks, checkpoints, custom)
3. **Checkpointing** — serialized state snapshots for recovery/resumption
4. **Human-in-the-Loop** — interruption and resumption without reprocessing
5. **Tracing** — native integration (LangSmith, OTEL)
6. **Task Queue** — distributed reliability via LangGraph Platform

### Performance Characteristics
- All operations constant relative to invocation history length
- Prevents performance degradation in long-running agents
- Starting/planning/running/finishing — each linear with relevant dimensions only

### Multi-Agent Benchmark Results
Three architectures tested:
- **Single Agent**: degrades sharply with multiple distractor domains
- **Swarm**: slightly outperforms supervisor overall
- **Supervisor**: more flexible but has "translation overhead"

**Supervisor optimization** — 3 improvements yielded ~50% performance gains:
1. Removing handoff messages to reduce context clutter
2. Adding `forward_messages` tool for direct user response forwarding
3. Tool naming optimization for routing

**Key finding**: Swarm performs better in closed environments; Supervisor ideal when third-party integration required. Custom architectures recommended for domain-specific applications.

### Why LangGraph Over Existing Frameworks
- DAG frameworks (Airflow) can't handle cyclic loops
- Durable engines (Temporal) add latency, degrade with history
- Neither supports streaming natively
- LangGraph purpose-built for LLM characteristics: high latency, flakiness, non-determinism

---

## 5. CREWAI

### Source Documents
- [CrewAI Documentation](https://docs.crewai.com)
- [CrewAI GitHub (43K+ stars)](https://github.com/crewAIInc/crewAI)
- [CrewAI Open Source Framework](https://crewai.com/open-source)

### Core Components (4)
1. **Agent** — role, goal (OKR), backstory (resume), tools (skills)
2. **Task** — description (requirements), expected_output (deliverable)
3. **Crew** — container coordinating agents and tasks
4. **Process** — workflow engine (Sequential, Hierarchical, Custom)

### Process Types
- **Sequential** — one by one in order
- **Hierarchical** — manager agent coordinates and assigns dynamically
- **Custom** — user-defined orchestration logic

### Memory Architecture (Unified Memory)
Single `Memory` class replacing separate short-term, long-term, entity, external memory:
- LLM analyzes content during storage — infers scope, categories, importance
- Hierarchical scope organization (filesystem-like tree)
- Composite scoring: `semantic (0.5) * similarity + recency (0.3) * decay + importance (0.2) * importance`
- Exponential decay with configurable half-life (default 30 days)

**Memory Features**:
- MemorySlice for cross-scope read access without write permissions
- Consolidation at 0.85 similarity threshold (LLM decides keep/update/delete/insert)
- Intra-batch deduplication at 0.98 cosine similarity
- Non-blocking saves with drain_writes() before recall
- Privacy flags and source tracking for multi-user isolation
- Shallow recall (~200ms, no LLM) vs Deep recall (multi-step analysis)

### Integration
- Supports all major LLM providers and embedding providers
- Default storage: LanceDB
- Flows with built-in memory: `self.remember()`, `self.recall()`, `self.extract_memories()`

### Enterprise Features
- CrewAI Flows — event-driven control for production
- Environment management, safe redeployment
- Integration triggers (Gmail, Slack, Salesforce)
- Structured outputs via Pydantic
- Human-in-the-loop triggers
- Live monitoring

---

## 6. MICROSOFT (Agent Framework / AutoGen)

### Source Documents
- [Microsoft Agent Framework Overview](https://learn.microsoft.com/en-us/agent-framework/overview/)
- [AI Agent Orchestration Patterns — Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns)
- [Introducing Microsoft Agent Framework](https://devblogs.microsoft.com/foundry/introducing-microsoft-agent-framework-the-open-source-engine-for-agentic-ai-apps/)
- [Agent Framework Version 1.0](https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/)

### Framework Evolution
- AutoGen + Semantic Kernel → Microsoft Agent Framework (1.0 GA, Q1 2026)
- AutoGen now in maintenance mode (community-managed, no new features)
- Combines AutoGen's simple abstractions with Semantic Kernel's enterprise features

### 5 Orchestration Patterns (Detailed)

**1. Sequential**
- Linear pipeline, each agent processes previous output
- Also known as: pipeline, prompt chaining, linear delegation
- When to avoid: stages are embarrassingly parallel, workflow needs backtracking

**2. Concurrent**
- Parallel agents on same task, results aggregated
- Also known as: fan-out/fan-in, scatter-gather, map-reduce
- Aggregation strategies: voting, weighted merging, LLM-synthesized summary
- When to avoid: agents need cumulative context, no conflict resolution strategy

**3. Group Chat**
- Multiple agents in shared conversation thread
- Chat manager coordinates flow and interaction modes
- **Maker-Checker loops**: generator creates, checker evaluates, cycle until approved
- Limit to 3 or fewer agents for effective control
- Supports human-in-the-loop as chat participant/observer

**4. Handoff**
- Dynamic delegation between specialized agents
- Full control transfers one agent at a time
- When to avoid: routing is deterministic, infinite loops possible

**5. Magentic**
- Manager builds dynamic task ledger, iterates/backtracks/delegates
- Also known as: dynamic orchestration, adaptive planning
- Best for open-ended problems with no predetermined plan
- When to avoid: solution path is deterministic, task is low complexity

### Implementation Considerations

**Context & State Management**:
- Decide what context the next agent requires
- Full raw context vs. compacted summary vs. fresh instructions only
- Monitor accumulated context size, use compaction between agents
- Persist shared state externally for multi-interaction workflows
- Scope persisted state to minimum necessary (token overhead + privacy)

**Reliability**:
- Implement timeout and retry mechanisms
- Graceful degradation for agent faults
- Validate agent output BEFORE passing to next agent
- Circuit breaker patterns for agent dependencies
- Compute isolation between agents
- Checkpoint features for recovery

**Security**:
- Authentication and secure networking between agents
- Principle of least privilege
- Security trimming per agent — must not return data inaccessible to user
- Content safety guardrails at multiple points (input, tool calls, tool responses, final output)

**Cost Optimization**:
- Assign each agent a model matching its task complexity
- Not every agent needs the most capable model
- Monitor token consumption per agent and per orchestration run
- Apply context compaction between agents

**Observability & Testing**:
- Instrument all agent operations and handoffs
- Track performance/resource metrics per agent
- Integration tests with scoring rubrics or LLM-as-judge (not exact-match)

**Human-in-the-Loop**:
- Identify mandatory vs optional input points
- Approval (advances workflow) vs feedback (loops back)
- Persist state at mandatory gates for resumption
- Scope HITL gates to specific tool invocations for sensitive operations only

### Common Pitfalls (Microsoft's List)
- Creating unnecessary coordination complexity
- Adding agents without meaningful specialization
- Overlooking latency of multi-hop communication
- Sharing mutable state between concurrent agents
- Using deterministic patterns for nondeterministic workflows (and vice versa)
- Ignoring resource constraints for concurrent orchestration
- Excessive context window growth

---

## 7. AMAZON AWS

### Source Documents
- [AI Agents in Enterprises: Best Practices with Bedrock AgentCore](https://aws.amazon.com/blogs/machine-learning/ai-agents-in-enterprises-best-practices-with-amazon-bedrock-agentcore/)
- [Amazon Bedrock AgentCore Memory: Building Context-Aware Agents](https://aws.amazon.com/blogs/machine-learning/amazon-bedrock-agentcore-memory-building-context-aware-agents/)
- [Advanced Fine-Tuning for Multi-Agent Orchestration: Patterns from Amazon at Scale](https://aws.amazon.com/blogs/machine-learning/advanced-fine-tuning-techniques-for-multi-agent-orchestration-patterns-from-amazon-at-scale/)
- [Creating Asynchronous AI Agents with Amazon Bedrock](https://aws.amazon.com/blogs/machine-learning/creating-asynchronous-ai-agents-with-amazon-bedrock/)
- [Building AI Agents on AWS: Practitioner's Guide](https://dev.to/aws-builders/building-ai-agents-on-aws-in-2025-a-practitioners-guide-to-bedrock-agentcore-and-beyond-4efn)

### Architecture Patterns
- **Sequential** — step-by-step processing
- **Hierarchical** — manager delegates to specialized workers
- **Peer-to-Peer** — agents communicate directly
- **Supervisor + Broker** — combines broker pattern with complex state management
- **Asynchronous agents** — event-driven via EventBridge

### AgentCore Platform
- Framework-agnostic agent deployment (any framework, any model)
- No infrastructure management required
- **Policy** — natural language boundaries for agent interactions, auto-checked at gateway
- SDK downloaded 2M+ times in 5 months (as of 2025)

### Memory Management
- **Short-term working memory** — immediate conversation context
- **Long-term intelligent memory** — persistent insights across sessions
- Both now available through AgentCore Memory service

### State Management
- DynamoDB for state persistence
- EventBridge for event routing
- AWS AppConfig for agent configuration
- Modular CloudFormation templates for deployment

### Observability
- OpenTelemetry-compatible format
- Real-time metrics: token usage, latency distributions, error rates, tool invocation patterns
- Supports CloudWatch, DataDog, Arize Phoenix, LangSmith, LangFuse

### Cost Management
- Agentic workflows consume MORE tokens than single-shot (reasoning + tool calls + iterations)
- Build cost monitoring from day one
- AgentCore Gateway for centralized control

### Security & Governance
- Fine-grained IAM roles per AgentCore component
- AWS Well-Architected Generative AI Lens
- Guardrails with natural language policies
- Regulatory compliance patterns

### Best Practices
- First question: "what problem are we solving?" NOT "what can this agent do?"
- Start with prototype, then apply disciplined engineering for production
- Design modular component architecture
- Implement monitoring dashboards for aggregate patterns at scale

---

## CROSS-COMPANY PATTERNS & CONSENSUS

### Universal Recommendations (All 7 Companies Agree)

**1. Start Simple, Add Complexity Only When Measured**
- Anthropic: "Implement simplicity first"
- OpenAI: "Start with most capable model to establish baselines"
- Microsoft: "Start with the right level of complexity"
- AWS: "First question is what problem are we solving"
- LangGraph: "Minimal assumptions about the future"

**2. Tool Design is Critical**
- All companies emphasize quality > quantity in tool design
- Clear naming, detailed descriptions, examples
- Consolidate related operations
- Return high-signal information only

**3. Human-in-the-Loop is Essential**
- Every framework provides HITL mechanisms
- Mandatory checkpoints for high-risk actions
- Persist state at interruption points
- Scope gates to specific operations (not entire workflows)

**4. Context/State Management is the Hard Problem**
- Compaction and summarization between agents
- External state persistence for long-running tasks
- Decide per-agent: full context vs summary vs fresh start
- Monitor context window growth

**5. Evaluation Requires Multi-Dimensional Approach**
- Code-based + Model-based + Human graders
- Grade outcomes, not paths
- Test both positive and negative cases
- Start with 20-50 tasks from real failures

### Emerging Standards
- **MCP (Model Context Protocol)** — adopted by Anthropic, OpenAI, Google, Microsoft
- **A2A (Agent-to-Agent)** — Google's protocol, supported on Vertex AI
- **AGENTS.md** — OpenAI's spec for agent description
- **OpenTelemetry** — becoming standard for agent observability

### Architecture Pattern Taxonomy (Unified View)

| Pattern | Anthropic | OpenAI | Microsoft | LangGraph | CrewAI | AWS |
|---------|-----------|--------|-----------|-----------|--------|-----|
| Sequential/Chaining | Prompt Chaining | — | Sequential | — | Sequential | Sequential |
| Routing/Handoff | Routing | Handoffs | Handoff | Swarm | — | — |
| Parallel | Parallelization | — | Concurrent | — | — | Peer-to-Peer |
| Orchestrator-Workers | Orchestrator-Workers | Manager | Magentic | Supervisor | Hierarchical | Hierarchical |
| Evaluator Loop | Evaluator-Optimizer | Guardrails | Maker-Checker | — | — | — |
| Group Discussion | — | — | Group Chat | — | — | — |
| Autonomous Agent | Agent Loop | Agent Loop | — | Agent Loop | Crew | Agent Loop |

### Key Differences Between Companies

**Anthropic** — most practical, pattern-focused, emphasizes simplicity and tool design quality
**OpenAI** — SDK-first approach, strong on guardrails and handoffs, provider-agnostic
**Google** — enterprise platform focus, A2A protocol, strong on memory and sessions
**LangGraph** — runtime-first, strong on state management and streaming, benchmarked patterns
**CrewAI** — role-based metaphor, strongest memory system, production-ready flows
**Microsoft** — most comprehensive pattern catalog, strong on reliability/security/cost
**AWS** — infrastructure-first, strong on observability and enterprise governance

---

*Research compiled: April 2026*
*Sources: 25+ primary documents from 7 major companies*
