# PKOS dependency tree

Module-level dependency map of `src/pkos`. Edges point from an importer to the `pkos.*` module it imports. Internal package `__init__` files are listed at the top of each section.

## routers/

_FastAPI routers: chat, agents, automations, content, memories, model, web client, Telegram bot_

- `api.py` → `pkos.configure`, `pkos.database`, `pkos.database.adapters`, `pkos.database.models`, `pkos.routers.helpers`, `pkos.utils`
- `api_agents.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.routers.helpers`, `pkos.utils`
- `api_automation.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.conversation`, `pkos.routers.helpers`, `pkos.utils`
- `api_chat.py` → `pkos.app.settings`, `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.conversation`, `pkos.processor.tools.online_search`, `pkos.routers.email`, `pkos.routers.helpers`, `pkos.routers.storage`, `pkos.utils`
- `api_content.py` → `pkos.database`, `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.content.docx.docx_to_entries`, `pkos.processor.content.pdf.pdf_to_entries`, `pkos.routers.helpers`, `pkos.utils`
- `api_memories.py` → `pkos.database.adapters`, `pkos.database.models`
- `api_model.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.routers.helpers`
- `email.py` → `pkos.utils`
- `helpers.py` → `pkos.database`, `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.content.docx.docx_to_entries`, `pkos.processor.content.github.github_to_entries`, `pkos.processor.content.images.image_to_entries`, `pkos.processor.content.instagram.instagram_to_entries`, `pkos.processor.content.markdown.markdown_to_entries`, `pkos.processor.content.org_mode.org_to_entries`, `pkos.processor.content.pdf.pdf_to_entries`, `pkos.processor.content.plaintext.plaintext_to_entries`, `pkos.processor.conversation`, `pkos.routers.email`, `pkos.search_filter.date_filter`, `pkos.search_filter.file_filter`, `pkos.search_filter.word_filter`, `pkos.search_type`, `pkos.utils`
- `storage.py`
- `telegram_bot.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.conversation`, `pkos.processor.tools.online_search`, `pkos.routers.helpers`, `pkos.utils`
- `web_client.py` → `pkos.database.adapters`, `pkos.routers.helpers`, `pkos.utils`

## processor/

_Content processors (docx, github, instagram, images, markdown, org, pdf, plaintext) and conversation pipeline (openai/anthropic/google providers)_

- `content.py`
- `content.docx.py`
- `content.docx.docx_to_entries.py` → `pkos.database.models`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.github.py`
- `content.github.github_to_entries.py` → `pkos.database.models`, `pkos.processor.content.markdown.markdown_to_entries`, `pkos.processor.content.org_mode.org_to_entries`, `pkos.processor.content.plaintext.plaintext_to_entries`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.images.py`
- `content.images.image_to_entries.py` → `pkos.database.models`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.instagram.instagram_to_entries.py` → `pkos.database.models`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.markdown.py`
- `content.markdown.markdown_to_entries.py` → `pkos.database.models`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.org_mode.py`
- `content.org_mode.org_to_entries.py` → `pkos.database.models`, `pkos.processor.content.org_mode`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.org_mode.orgnode.py`
- `content.pdf.py`
- `content.pdf.pdf_to_entries.py` → `pkos.database.models`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.plaintext.py`
- `content.plaintext.plaintext_to_entries.py` → `pkos.database.models`, `pkos.processor.content.text_to_entries`, `pkos.utils`
- `content.text_to_entries.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.search_filter.date_filter`, `pkos.utils`
- `conversation.py`
- `conversation.anthropic.py`
- `conversation.anthropic.anthropic_chat.py` → `pkos.processor.conversation`
- `conversation.anthropic.utils.py` → `pkos.processor.conversation`, `pkos.utils`
- `conversation.google.py`
- `conversation.google.gemini_chat.py` → `pkos.processor.conversation`
- `conversation.google.utils.py` → `pkos.processor.conversation`, `pkos.utils`
- `conversation.openai.py`
- `conversation.openai.gpt.py` → `pkos.processor.conversation`, `pkos.utils`
- `conversation.openai.utils.py` → `pkos.processor.conversation`, `pkos.utils`
- `conversation.prompts.py`
- `conversation.utils.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.conversation`, `pkos.search_filter.base_filter`, `pkos.search_filter.date_filter`, `pkos.search_filter.file_filter`, `pkos.search_filter.word_filter`, `pkos.utils`
- `embeddings.py` → `pkos.database.models`, `pkos.utils`
- `tools.py`
- `tools.online_search.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.routers.helpers`, `pkos.utils`

## database/

_Django models, adapters (single DB access layer), admin, management commands_

- `adapters.py` → `pkos.database.models`, `pkos.processor.conversation`, `pkos.search_filter.date_filter`, `pkos.search_filter.file_filter`, `pkos.search_filter.word_filter`, `pkos.utils`
- `admin.py` → `pkos.database.models`
- `apps.py`
- `management.py`
- `management.commands.py`
- `management.commands.change_default_model.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.embeddings`
- `management.commands.delete_orphaned_fileobjects.py` → `pkos.database.models`
- `management.commands.manage_memories.py` → `pkos.configure`, `pkos.database.adapters`, `pkos.database.models`, `pkos.routers.helpers`
- `models.py`
- `tests.py`

## utils/

_State, config, constants, CLI, helpers, rawconfig, yaml_

- `cli.py`
- `config.py`
- `constants.py`
- `helpers.py` → `pkos.utils`
- `initialization.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.conversation`, `pkos.utils`
- `jsonl.py` → `pkos.utils`
- `models.py`
- `rawconfig.py` → `pkos.utils`
- `state.py` → `pkos.database.models`, `pkos.processor.embeddings`, `pkos.utils`
- `yaml.py`

## search_type/

_Semantic text search over the content index_

- `text_search.py` → `pkos.database.adapters`, `pkos.database.models`, `pkos.processor.content.text_to_entries`, `pkos.utils`

## search_filter/

_Query filters: date, word, file_

- `base_filter.py`
- `date_filter.py` → `pkos.search_filter.base_filter`, `pkos.utils`
- `file_filter.py` → `pkos.search_filter.base_filter`, `pkos.utils`
- `word_filter.py` → `pkos.search_filter.base_filter`, `pkos.utils`

## app/

_Django settings_

- `asgi.py`
- `settings.py` → `pkos.utils`
- `urls.py`

