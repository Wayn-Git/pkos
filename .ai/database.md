# Database Schema

## Overview

PostgreSQL 14+ with **pgvector** extension for vector similarity search. All models defined in `src/pkos/database/models/__init__.py` (700+ lines). 101 migrations in `src/pkos/database/migrations/`.

## Entity Relationship Diagram

```mermaid
erDiagram
    KHOJUSER ||--o{ CONVERSATION : owns
    KHOJUSER ||--o{ ENTRY : indexes
    KHOJUSER ||--o{ FILEOBJECT : stores
    KHOJUSER ||--o{ AGENT : creates
    KHOJUSER ||--o{ USERMEMORY : remembers
    KHOJUSER ||--o{ GITHUBCONFIG : configures
    KHOJUSER ||--o{ INSTAGRAMCONFIG : configures
    KHOJUSER ||--o{ USERCONVERSATIONCONFIG : configures
    KHOJUSER ||--o{ USERREQUESTS : rate_limits
    KHOJUSER ||--o{ RATELIMITRECORD : rate_limits

    AGENT ||--o{ CONVERSATION : assigned_to
    AGENT ||--o{ ENTRY : owns
    AGENT ||--o{ FILEOBJECT : owns
    AGENT ||--o{ USERMEMORY : owns
    AGENT }|--|| CHATMODEL : uses

    CONVERSATION ||--|| PUBLICCONVERSATION : can_share_as
    CONVERSATION }|--|| AGENT : uses

    ENTRY }|--|| SEARCHMODELCONFIG : uses
    ENTRY }|--|| FILEOBJECT : belongs_to
    ENTRY ||--o{ ENTRYDATES : has_dates

    USERMEMORY }|--|| SEARCHMODELCONFIG : uses
    USERMEMORY }|--|| AGENT : scoped_to

    SERVERCHATSETTINGS }|--|| CHATMODEL : chat_default
    SERVERCHATSETTINGS }|--|| CHATMODEL : chat_advanced
    SERVERCHATSETTINGS }|--|| CHATMODEL : think_free_fast
    SERVERCHATSETTINGS }|--|| CHATMODEL : think_free_deep
    SERVERCHATSETTINGS }|--|| CHATMODEL : think_paid_fast
    SERVERCHATSETTINGS }|--|| CHATMODEL : think_paid_deep
    SERVERCHATSETTINGS }|--|| WEBSCRAPER : uses

    CHATMODEL }|--|| AIMODELAPI : uses
    GITHUBCONFIG ||--o{ GITHUBREPOCONFIG : has_repos
```

## Core Tables

### `database_khojuser` (Custom User Model)
```sql
id              BIGSERIAL PRIMARY KEY
password        VARCHAR(128)          -- Django auth hash
last_login      TIMESTAMPTZ
is_superuser    BOOLEAN DEFAULT FALSE
username        VARCHAR(150) UNIQUE
first_name      VARCHAR(150)
last_name       VARCHAR(150)
email           VARCHAR(254) UNIQUE
is_staff        BOOLEAN DEFAULT FALSE
is_active       BOOLEAN DEFAULT TRUE
date_joined     TIMESTAMPTZ
uuid            UUID UNIQUE DEFAULT gen_random_uuid()
phone_number    VARCHAR(20)           -- phonenumber_field
verified_phone_number BOOLEAN DEFAULT FALSE
verified_email  BOOLEAN DEFAULT FALSE
email_verification_code VARCHAR(200)
email_verification_code_expiry TIMESTAMPTZ
```
**Notes:** Extends `AbstractUser`. Single-user system — only one real user (`default`).

---

### `database_conversation`
```sql
id              UUID PRIMARY KEY DEFAULT gen_random_uuid()
created_at      TIMESTAMPTZ DEFAULT NOW()
updated_at      TIMESTAMPTZ DEFAULT NOW()
user_id         BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
conversation_log JSONB DEFAULT '{}'   -- Full chat history
slug            VARCHAR(200)           -- Display title (auto-generated)
title           VARCHAR(500)           -- User-set title
agent_id        BIGINT REFERENCES database_agent(id) ON DELETE SET NULL
file_filters    JSONB DEFAULT '[]'     -- List of file paths to filter
```
**Indexes:** `id` (PK), `user_id`, `updated_at`

---

### `database_entry` (Document Chunks + Embeddings)
```sql
id              BIGSERIAL PRIMARY KEY
created_at      TIMESTAMPTZ DEFAULT NOW()
updated_at      TIMESTAMPTZ DEFAULT NOW()
user_id         BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
agent_id        BIGINT REFERENCES database_agent(id) ON DELETE CASCADE
embeddings      VECTOR(768)            -- pgvector, dimension varies by model
raw             TEXT                   -- Original chunk
compiled        TEXT                   -- Processed chunk (heading + text)
heading         VARCHAR(1000)          -- Section heading
file_source     VARCHAR(30)            -- computer, github, instagram
file_type       VARCHAR(30)            -- markdown, pdf, org, plaintext, image, github, instagram, docx
file_path       VARCHAR(400)           -- Original file path
file_name       VARCHAR(400)           -- Original file name
url             VARCHAR(400)           -- Source URL (GitHub, Instagram)
hashed_value    VARCHAR(100)           -- MD5 of compiled for dedup
corpus_id       UUID DEFAULT gen_random_uuid()  -- Groups chunks from same doc
search_model_id BIGINT REFERENCES database_searchmodelconfig(id) ON DELETE SET NULL
file_object_id  BIGINT REFERENCES database_fileobject(id) ON DELETE CASCADE
```
**Indexes:** `user_id`, `file_path`, `hashed_value`, `corpus_id`, `embeddings` (HNSW/IVFFlat via pgvector)

---

### `database_fileobject` (Full Document Text)
```sql
id              BIGSERIAL PRIMARY KEY
created_at      TIMESTAMPTZ DEFAULT NOW()
updated_at      TIMESTAMPTZ DEFAULT NOW()
file_name       VARCHAR(400)
raw_text        TEXT                   -- Full extracted text
user_id         BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
agent_id        BIGINT REFERENCES database_agent(id) ON DELETE CASCADE
```
**Purpose:** Stores complete file text for export, summarization, and re-chunking.

---

### `database_agent` (Personas)
```sql
id              BIGSERIAL PRIMARY KEY
created_at      TIMESTAMPTZ DEFAULT NOW()
updated_at      TIMESTAMPTZ DEFAULT NOW()
creator_id      BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
name            VARCHAR(200)
personality     TEXT                   -- System prompt
input_tools     VARCHAR[]              -- ["notes", "online", "webpage"]
output_modes    VARCHAR[]              -- ["diagram"]
managed_by_admin BOOLEAN DEFAULT FALSE
chat_model_id   BIGINT REFERENCES database_chatmodel(id) ON DELETE CASCADE
slug            VARCHAR(200) UNIQUE    -- URL-friendly identifier
style_color     VARCHAR(200)           -- Enum: blue, green, red, etc.
style_icon      VARCHAR(200)           -- Enum: Lightbulb, Robot, Code, etc.
privacy_level   VARCHAR(30)            -- public, private, protected
is_hidden       BOOLEAN DEFAULT FALSE
```

---

### `database_chatmodel` (LLM Configurations)
```sql
id                          BIGSERIAL PRIMARY KEY
created_at                  TIMESTAMPTZ DEFAULT NOW()
updated_at                  TIMESTAMPTZ DEFAULT NOW()
max_prompt_size             INTEGER                -- Context window
subscribed_max_prompt_size  INTEGER                -- For premium users
tokenizer                   VARCHAR(200)           -- tiktoken encoding name
name                        VARCHAR(200) DEFAULT 'gemini-2.5-flash'
friendly_name               VARCHAR(200)           -- Display name
model_type                  VARCHAR(200)           -- openai, anthropic, google
price_tier                  VARCHAR(20)            -- free, standard
vision_enabled              BOOLEAN DEFAULT FALSE
ai_model_api_id             BIGINT REFERENCES database_aimodelapi(id) ON DELETE SET NULL
description                 TEXT
strengths                   TEXT
```

---

### `database_aimodelapi` (API Credentials)
```sql
id              BIGSERIAL PRIMARY KEY
created_at      TIMESTAMPTZ DEFAULT NOW()
updated_at      TIMESTAMPTZ DEFAULT NOW()
name            VARCHAR(200)           -- e.g., "OpenAI", "Ollama"
api_key         VARCHAR(4000)          -- Encrypted in production
api_base_url    VARCHAR(200)           -- Optional custom endpoint
```

---

### `database_searchmodelconfig` (Embedding Models)
```sql
id                              BIGSERIAL PRIMARY KEY
created_at                      TIMESTAMPTZ DEFAULT NOW()
updated_at                      TIMESTAMPTZ DEFAULT NOW()
name                            VARCHAR(200) DEFAULT 'default'
model_type                      VARCHAR(200)           -- text
bi_encoder                      VARCHAR(200)           -- e.g., "thenlper/gte-small"
bi_encoder_model_config         JSONB DEFAULT '{}'     -- device, trust_remote_code
bi_encoder_query_encode_config  JSONB DEFAULT '{}'     -- prompt, normalize_embeddings
bi_encoder_docs_encode_config   JSONB DEFAULT '{}'
cross_encoder                   VARCHAR(200)           -- e.g., "mixedbread-ai/mxbai-rerank-xsmall-v1"
cross_encoder_model_config      JSONB DEFAULT '{}'
embeddings_inference_endpoint   VARCHAR(200)           -- HF Inference API, etc.
embeddings_inference_endpoint_api_key VARCHAR(200)
embeddings_inference_endpoint_type VARCHAR(200)        -- huggingface, openai, local
cross_encoder_inference_endpoint VARCHAR(200)
cross_encoder_inference_endpoint_api_key VARCHAR(200)
bi_encoder_confidence_threshold FLOAT DEFAULT 0.18
```

---

### `database_usermemory` (Long-term Facts)
```sql
id              BIGSERIAL PRIMARY KEY
created_at      TIMESTAMPTZ DEFAULT NOW()
updated_at      TIMESTAMPTZ DEFAULT NOW()
user_id         BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
agent_id        BIGINT REFERENCES database_agent(id) ON DELETE CASCADE
embeddings      VECTOR(768)            -- pgvector
raw             TEXT                   -- Fact text
search_model_id BIGINT REFERENCES database_searchmodelconfig(id) ON DELETE SET NULL
```

---

### `database_serverchatsettings` (Server-wide Model Slots)
```sql
id                      BIGSERIAL PRIMARY KEY
created_at              TIMESTAMPTZ DEFAULT NOW()
updated_at              TIMESTAMPTZ DEFAULT NOW()
chat_default_id         BIGINT REFERENCES database_chatmodel(id) ON DELETE SET NULL
chat_advanced_id        BIGINT REFERENCES database_chatmodel(id) ON DELETE SET NULL
think_free_fast_id      BIGINT REFERENCES database_chatmodel(id) ON DELETE SET NULL
think_free_deep_id      BIGINT REFERENCES database_chatmodel(id) ON DELETE SET NULL
think_paid_fast_id      BIGINT REFERENCES database_chatmodel(id) ON DELETE SET NULL
think_paid_deep_id      BIGINT REFERENCES database_chatmodel(id) ON DELETE SET NULL
web_scraper_id          BIGINT REFERENCES database_webscraper(id) ON DELETE SET NULL
priority                INTEGER UNIQUE         -- Lower = higher priority
memory_mode             VARCHAR(20)            -- disabled, enabled_default_off, enabled_default_on
```

---

### `database_webscraper` (Web Search Services)
```sql
id              BIGSERIAL PRIMARY KEY
created_at      TIMESTAMPTZ DEFAULT NOW()
updated_at      TIMESTAMPTZ DEFAULT NOW()
name            VARCHAR(200) UNIQUE
type            VARCHAR(20)            -- firecrawl, olostep, exa, direct
api_key         VARCHAR(200)
api_url         VARCHAR(200)
priority        INTEGER UNIQUE
```

---

### `database_processlock` (Distributed Locking)
```sql
id                      BIGSERIAL PRIMARY KEY
created_at              TIMESTAMPTZ DEFAULT NOW()
updated_at              TIMESTAMPTZ DEFAULT NOW()
name                    VARCHAR(200) UNIQUE    -- index_content, scheduled_job, schedule_leader, apply_migrations
started_at              TIMESTAMPTZ DEFAULT NOW()
max_duration_in_seconds INTEGER DEFAULT 43200  -- 12 hours
```

---

### `database_entrydates` (Temporal Queries)
```sql
id          BIGSERIAL PRIMARY KEY
created_at  TIMESTAMPTZ DEFAULT NOW()
updated_at  TIMESTAMPTZ DEFAULT NOW()
date        DATE                       -- Extracted date from content
entry_id    BIGINT REFERENCES database_entry(id) ON DELETE CASCADE
```
**Index:** `date`

---

### `database_userconversationconfig` (User Model Preference)
```sql
id          BIGSERIAL PRIMARY KEY
created_at  TIMESTAMPTZ DEFAULT NOW()
updated_at  TIMESTAMPTZ DEFAULT NOW()
user_id     BIGINT UNIQUE REFERENCES database_khojuser(id) ON DELETE CASCADE
setting_id  BIGINT REFERENCES database_chatmodel(id) ON DELETE SET NULL
enable_memory BOOLEAN DEFAULT TRUE
```

---

### `database_publicconversation` (Shareable Links)
```sql
id                  BIGSERIAL PRIMARY KEY
created_at          TIMESTAMPTZ DEFAULT NOW()
updated_at          TIMESTAMPTZ DEFAULT NOW()
source_owner_id     BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
conversation_log    JSONB DEFAULT '{}'
slug                VARCHAR(200) UNIQUE
title               VARCHAR(200)
agent_id            BIGINT REFERENCES database_agent(id) ON DELETE SET NULL
```

---

### `database_reflectivequestion` (Conversation Starters)
```sql
id          BIGSERIAL PRIMARY KEY
created_at  TIMESTAMPTZ DEFAULT NOW()
updated_at  TIMESTAMPTZ DEFAULT NOW()
question    VARCHAR(500)
user_id     BIGINT REFERENCES database_khojuser(id) ON DELETE SET NULL  -- NULL = global
```

---

### `database_githubconfig` / `database_githubrepoconfig`
```sql
-- database_githubconfig
id          BIGSERIAL PRIMARY KEY
pat_token   VARCHAR(200)
user_id     BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE

-- database_githubrepoconfig
id              BIGSERIAL PRIMARY KEY
name            VARCHAR(200)
owner           VARCHAR(200)
branch          VARCHAR(200)
github_config_id BIGINT REFERENCES database_githubconfig(id) ON DELETE CASCADE
```

---

### `database_instagramconfig`
```sql
id          BIGSERIAL PRIMARY KEY
created_at  TIMESTAMPTZ DEFAULT NOW()
updated_at  TIMESTAMPTZ DEFAULT NOW()
user_id     BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
urls        VARCHAR[]                -- Instagram post/reel URLs
```

---

### `database_userrequests` / `database_ratelimitrecord` (Rate Limiting)
```sql
-- database_userrequests (legacy)
id          BIGSERIAL PRIMARY KEY
created_at  TIMESTAMPTZ DEFAULT NOW()
updated_at  TIMESTAMPTZ DEFAULT NOW()
user_id     BIGINT REFERENCES database_khojuser(id) ON DELETE CASCADE
slug        VARCHAR(200)

-- database_ratelimitrecord (current)
id          BIGSERIAL PRIMARY KEY
created_at  TIMESTAMPTZ DEFAULT NOW()
updated_at  TIMESTAMPTZ DEFAULT NOW()
identifier  VARCHAR(255)             -- IP or email
slug        VARCHAR(255)             -- Limit type
```
**Index:** `(identifier, slug, created_at)` DESC

---

### `database_datastore` (Key-Value Store)
```sql
id          BIGSERIAL PRIMARY KEY
created_at  TIMESTAMPTZ DEFAULT NOW()
updated_at  TIMESTAMPTZ DEFAULT NOW()
key         VARCHAR(200) UNIQUE
value       JSONB DEFAULT '{}'
private     BOOLEAN DEFAULT FALSE
owner_id    BIGINT REFERENCES database_khojuser(id) ON DELETE SET NULL
```

---

## Vector Search

### pgvector Configuration
- Extension created in migration `0003_vector_extension.py`
- `VectorField(dimensions=None)` — Dynamic dimensions per embedding model
- Cosine distance via `CosineDistance("embeddings", query_vector)`
- HNSW index recommended for production (not auto-created)

### Search Flow
```python
# EntryAdapters.search_with_embeddings()
relevant_entries = EntryAdapters.apply_filters(user, query, file_type, agent)
relevant_entries = relevant_entries.annotate(
    distance=CosineDistance("embeddings", query_embedding)
).filter(distance__lte=max_distance).order_by("distance")[:max_results]

# Cross-encoder rerank (in helpers.py execute_search)
cross_scores = cross_encoder_model.predict(query, hits)
# Re-sort by cross-encoder score
```

---

## Migrations

**Location:** `src/pkos/database/migrations/0001_*.py` → `0101_*.py`

**Key Milestones:**
| Migration | Description |
|-----------|-------------|
| 0001 | Initial KhojUser |
| 0003 | pgvector extension |
| 0007 | Conversation model |
| 0017-0018 | SearchModelConfig (embedding config) |
| 0031 | Agent + Conversation.agent |
| 0045 | FileObject model |
| 0076 | Major refactor: AiModelApi, ChatModel, ServerChatSettings |
| 0096 | MCPServer (unused in PKOS) |
| 0099 | UserMemory |
| 0100 | Remove excised features (billing, orgs, etc.) |
| 0101 | InstagramConfig |

**Applied automatically on startup** via `call_command("migrate", "--noinput")` in `main.py`.

---

## Data Flow Summary

```
User uploads file
       │
       ▼
FileObject created (full text)
       │
       ▼
TextToEntries.split_entries_by_max_tokens() → chunks
       │
       ▼
EmbeddingsModel.embed_documents() → vectors
       │
       ▼
Entry bulk_create (chunks + vectors + metadata)
       │
       ▼
EntryDates bulk_create (extracted dates)
       │
       ▼
Search: EntryAdapters.search_with_embeddings()
       │
       ▼
CrossEncoderModel.predict() → rerank
       │
       ▼
Results returned to chat pipeline
```

---

## Common Queries

### Get User's Conversations (Recent First)
```python
Conversation.objects.filter(user=user).prefetch_related("agent").order_by("-updated_at")
```

### Semantic Search with Filters
```python
EntryAdapters.apply_filters(user, query, file_type, agent)
    .annotate(distance=CosineDistance("embeddings", query_vec))
    .filter(distance__lte=threshold)
    .order_by("distance")[:n]
```

### Get Default Chat Model (Priority Order)
```python
# ServerChatSettings.chat_advanced
# → ServerChatSettings.chat_default
# → UserConversationConfig.setting
# → ChatModel.objects.first()
```

### Check Memory Enabled
```python
# ServerChatSettings.memory_mode:
# DISABLED → False
# ENABLED_DEFAULT_OFF → user_config.enable_memory (default False)
# ENABLED_DEFAULT_ON → user_config.enable_memory (default True)
# No server config → True
```