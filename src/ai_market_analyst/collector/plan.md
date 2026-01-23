# Collector Module Implementation Plan

## Overview

The Collector acts as an intelligent bridge between internal strategic goals (Topics from `TeamInfoAggregate`) and external world events. It searches for relevant news using Tavily, validates relevance, and produces reasoned intelligence items.

---

## Domain Model (Available for Use)

### Input Data Structures
- **`TeamInfoAggregate`**: Contains `topics: List[Topic]` and `teams_by_topic: Dict[str, List[str]]`
- **`Topic`**: Contains `name: str`
- **`ExpertInput`** (optional): Contains `guidelines: str`
- **`CompanyInfo`** (optional): Contains `strategy: str`

### Output Data Structures
- **`CollectedInformation`**: Contains `information: List[RelevantInfo]`
- **`RelevantInfo`**: Contains `tagline: str`, `source: str`, `relevance_logic: RelevanceLogic`
- **`RelevanceLogic`**: Contains `reason: str`, `relevent_topics: List[str]`

### Interfaces
- **`Collector`** (ABC): `async def collect(team_info_aggregate, expert_input, company_info) -> CollectedInformation`
- **`Agent`** (ABC): `async def generate(user_prompt, system_prompt) -> str` and `async def chat(messages) -> str`

---

## Implementation Components

### 1. Search Client (`search_client.py`)

**Purpose**: Wrapper around Tavily API for news search.

**Responsibilities**:
- Execute search queries against Tavily
- Apply time filtering (last 7 days)
- Return raw search results

**Internal Data Structure**:
```python
class SearchResult(BaseModel):
    title: str
    url: str
    content: str
    published_date: Optional[str]
    score: float
```

**Interface**:
```python
class SearchClient(ABC):
    @abstractmethod
    async def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        pass
```

---

### 2. Query Generator (`query_generator.py`)

**Purpose**: Transform abstract Topics into concrete, news-oriented search queries.

**Responsibilities**:
- Take a `Topic` and optional context (`CompanyInfo`, `ExpertInput`)
- Use an `Agent` to generate multiple search queries per topic
- Example: "Competitor Pricing" → "Competitor X price increase 2024", "market pricing trends Q1 2024"

**Interface**:
```python
class QueryGenerator:
    def __init__(self, agent: Agent):
        ...
    
    async def generate_queries(
        self, 
        topic: Topic, 
        company_info: Optional[CompanyInfo],
        expert_input: Optional[ExpertInput]
    ) -> List[str]:
        pass
```

---

### 3. Source Filter (`source_filter.py`)

**Purpose**: Filter out low-quality or spam domains.

**Responsibilities**:
- Maintain allow/block lists for domains
- Filter search results based on source quality
- Optionally use `Agent` for AI-based quality evaluation

**Interface**:
```python
class SourceFilter:
    def __init__(self, blocked_domains: List[str] = None, allowed_domains: List[str] = None):
        ...
    
    def filter(self, results: List[SearchResult]) -> List[SearchResult]:
        pass
```

---

### 4. Relevance Evaluator (`relevance_evaluator.py`)

**Purpose**: The reasoning layer - validates search results against original topics.

**Responsibilities**:
- Perform "Relevance Check" on every search result
- Generate a "Reasoning Statement" explaining why the news matters for the Goal Tag
- Reject results that don't pass relevance threshold
- Return `RelevantInfo` with populated `RelevanceLogic`

**Interface**:
```python
class RelevanceEvaluator:
    def __init__(self, agent: Agent):
        ...
    
    async def evaluate(
        self, 
        result: SearchResult, 
        topic: Topic,
        company_info: Optional[CompanyInfo],
        expert_input: Optional[ExpertInput]
    ) -> Optional[RelevantInfo]:
        """Returns RelevantInfo if relevant, None if rejected."""
        pass
```

---

### 5. Collector Implementation (`collector_impl.py`)

**Purpose**: Orchestrate all components to implement the `Collector` interface.

**Responsibilities**:
- Coordinate the full collection pipeline:
  1. Extract topics from `TeamInfoAggregate`
  2. Generate queries for each topic
  3. Execute searches via `SearchClient`
  4. Filter results via `SourceFilter`
  5. Evaluate relevance via `RelevanceEvaluator`
  6. Aggregate into `CollectedInformation`

**Interface**:
```python
class CollectorImpl(Collector):
    def __init__(
        self, 
        search_client: SearchClient,
        query_generator: QueryGenerator,
        source_filter: SourceFilter,
        relevance_evaluator: RelevanceEvaluator
    ):
        ...
    
    async def collect(
        self, 
        team_info_aggregate: TeamInfoAggregate,
        expert_input: Optional[ExpertInput],
        company_info: Optional[CompanyInfo]
    ) -> CollectedInformation:
        pass
```

---

## File Structure

```
collector/
├── __init__.py
├── plan.md
├── collector_impl.py          # Main Collector implementation
├── query_generator.py         # Topic → Search queries
├── relevance_evaluator.py     # Reasoning layer
├── source_filter.py           # Domain quality filtering
├── search_client.py           # SearchClient ABC + SearchResult model
└── tavily_search_client.py    # Tavily implementation of SearchClient
```

---

## Implementation Order

1. **`search_client.py`** - Define `SearchResult` model and `SearchClient` ABC
2. **`tavily_search_client.py`** - Implement Tavily-specific search client
3. **`source_filter.py`** - Implement domain filtering (no external deps)
4. **`query_generator.py`** - Implement query generation using `Agent`
5. **`relevance_evaluator.py`** - Implement reasoning layer using `Agent`
6. **`collector_impl.py`** - Wire everything together
7. **`__init__.py`** - Export public API

---

## Dependencies

### External (to add to pyproject.toml)
- `tavily-python` - Tavily API client

### Internal (from domain only)
- `ai_market_analyst.domain.data.collected_information` → `CollectedInformation`, `RelevantInfo`, `RelevanceLogic`
- `ai_market_analyst.domain.data.team_info_aggregate` → `TeamInfoAggregate`
- `ai_market_analyst.domain.data.topic` → `Topic`
- `ai_market_analyst.domain.data.expert_input` → `ExpertInput`
- `ai_market_analyst.domain.data.company_info` → `CompanyInfo`
- `ai_market_analyst.domain.interfaces.collector` → `Collector`
- `ai_market_analyst.domain.interfaces.agent` → `Agent`

---

## Configuration

The collector will need:
- `TAVILY_API_KEY` - API key for Tavily search
- `SEARCH_TIME_WINDOW_DAYS` - Default: 7 days
- `MAX_RESULTS_PER_QUERY` - Default: 10
- `BLOCKED_DOMAINS` - List of domains to exclude
