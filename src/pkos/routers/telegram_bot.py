"""Telegram bot for PKOS.

Long-polls the Telegram Bot API and answers text messages with the PKOS chat
pipeline (documents, online search and memories supported). Polling runs on the
background scheduler while PKOS_TELEGRAM_BOT_TOKEN is set.

Configuration:
- PKOS_TELEGRAM_BOT_TOKEN: bot token from @BotFather. Enables the bot.
- PKOS_TELEGRAM_ALLOWED_CHAT_IDS: optional comma-separated list of chat ids
  allowed to talk to the bot. Defaults to allowing all chats.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional

import requests

from pkos.database.adapters import ConversationAdapters, UserMemoryAdapters
from pkos.database.models import KhojUser
from pkos.processor.conversation.utils import ResponseWithThought, save_to_conversation_log
from pkos.processor.tools.online_search import search_online
from pkos.routers.helpers import (
    aget_data_sources_and_output_format,
    agenerate_chat_response,
    get_conversation_command,
    search_documents,
)
from pkos.utils.helpers import ConversationCommand, is_none_or_empty

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE_URL = "https://api.telegram.org/bot{token}"


async def noop_status_sender(event_type, data):
    """No-op async generator to satisfy status callbacks of the chat pipeline."""
    yield
    return


class TelegramBot:
    def __init__(self, token: str, user: KhojUser, allowed_chat_ids: Optional[List[str]] = None):
        self.token = token
        self.user = user
        self.allowed_chat_ids = set(allowed_chat_ids or [])
        self.api_base_url = TELEGRAM_API_BASE_URL.format(token=token)
        self._offset = 0
        self._conversation_lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # Polling
    # ------------------------------------------------------------------
    def poll_once(self):
        """Poll Telegram for updates and handle them. Entrypoint for the scheduler."""
        if not self.token:
            return
        asyncio.run(self._poll_once_async())

    async def _poll_once_async(self):
        try:
            updates = await self._get_updates()
        except Exception as e:
            logger.warning(f"Telegram bot failed to fetch updates: {e}")
            return

        for update in updates:
            if not self._handle_update(update):
                logger.error("Telegram bot failed to handle update", exc_info=True)

        # Always advance past the last processed update, even if handling failed,
        # to avoid getting stuck replaying a malformed update forever.
        if updates:
            self._offset = max(self._offset, updates[-1].get("update_id", 0) + 1)

    def _handle_update(self, update: dict) -> bool:
        if "message" not in update:
            return True
        message = update["message"]
        chat_id = message.get("chat", {}).get("id")
        text = message.get("text")

        if chat_id is None or text is None:
            return True

        if self.allowed_chat_ids and str(chat_id) not in self.allowed_chat_ids:
            logger.info(f"Ignoring message from unauthorized Telegram chat {chat_id}")
            return True

        if text == "/start":
            return self._send_message(chat_id, "Hello! I am your PKOS assistant. Ask me anything about your notes.")
        if text.startswith("/"):
            return True

        asyncio.create_task(self._answer_message_async(chat_id, text))
        return True

    async def _get_updates(self) -> List[dict]:
        """Fetch pending updates via short polling."""
        response = await asyncio.to_thread(
            requests.get,
            f"{self.api_base_url}/getUpdates",
            params={"offset": self._offset, "timeout": 0, "allowed_updates": ["message"]},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload.get("ok"):
            raise RuntimeError(f"Telegram API error: {payload}")
        return payload.get("result", [])

    # ------------------------------------------------------------------
    # Chat pipeline
    # ------------------------------------------------------------------
    async def _answer_message_async(self, chat_id, text: str):
        try:
            async with self._conversation_lock:
                response_text = await self._generate_response(chat_id, text)
            self._send_message(chat_id, response_text)
        except Exception as e:
            logger.error(f"Telegram bot failed to answer {chat_id}: {e}", exc_info=True)
            self._send_message(chat_id, f"Sorry, I ran into an error: {e}")

    async def _generate_response(self, chat_id: int, text: str) -> str:
        conversation = await self._get_or_create_conversation(chat_id)
        chat_history = conversation.messages

        conversation_commands = [get_conversation_command(text)]

        compiled_references: List[dict] = []
        online_results: Dict = {}
        code_results: Dict = {}

        if conversation_commands == [ConversationCommand.Default]:
            chosen_io = await aget_data_sources_and_output_format(
                text,
                chat_history,
                user=self.user,
                agent=None,
                tracer={},
            )
            conversation_commands = chosen_io.get("sources") + [chosen_io.get("output")]

        relevant_memories = []
        if await ConversationAdapters.ais_memory_enabled(self.user):
            relevant_memories = await UserMemoryAdapters.search_memories(query=text, user=self.user)

        conversation_commands_str = ", ".join([cmd.value for cmd in conversation_commands])
        logger.info(f"Telegram chat {chat_id} using tools: {conversation_commands_str}")

        if ConversationCommand.Notes in conversation_commands:
            try:
                async for result in search_documents(
                    text,
                    7,
                    0.2,
                    self.user,
                    chat_history,
                    str(conversation.id),
                    conversation_commands,
                    send_status_func=noop_status_sender,
                    relevant_memories=relevant_memories,
                    tracer={},
                ):
                    compiled_references.extend(result[0])
            except Exception as e:
                logger.warning(f"Telegram bot document search failed: {e}", exc_info=True)

        if ConversationCommand.Online in conversation_commands:
            try:
                async for result in search_online(
                    text,
                    chat_history,
                    None,
                    self.user,
                    noop_status_sender,
                    relevant_memories=relevant_memories,
                    tracer={},
                ):
                    if not (isinstance(result, dict) and "type" in result):
                        online_results = result
            except Exception as e:
                logger.warning(f"Telegram bot online search failed: {e}", exc_info=True)

        llm_response, _ = await agenerate_chat_response(
            q=text,
            chat_history=chat_history,
            conversation=conversation,
            compiled_references=compiled_references,
            online_results=online_results,
            code_results=code_results,
            user=self.user,
            user_name=self.user.get_full_name() or self.user.username,
            relevant_memories=relevant_memories,
            tracer={},
        )

        full_response = ""
        async for item in llm_response:
            if item is None or not isinstance(item, ResponseWithThought):
                continue
            full_response += item.text or ""

        await save_to_conversation_log(
            text,
            chat_response=full_response,
            user=self.user,
            compiled_references=compiled_references,
            online_results=online_results,
            code_results=code_results,
            conversation_id=str(conversation.id),
            relevant_memories=relevant_memories,
            tracer={},
        )

        return full_response.strip() or "I don't have an answer for that yet."

    async def _get_or_create_conversation(self, chat_id: int):
        title = self._conversation_title(chat_id)
        conversation = await ConversationAdapters.aget_conversation_by_title(self.user, title)
        if conversation is None:
            conversation = await ConversationAdapters.acreate_conversation_session(self.user, title=title)
        return conversation

    @staticmethod
    def _conversation_title(chat_id: int) -> str:
        return f"Telegram {chat_id}"

    # ------------------------------------------------------------------
    # Telegram API helpers
    # ------------------------------------------------------------------
    def _send_message(self, chat_id: int, text: str) -> bool:
        try:
            response = requests.post(
                f"{self.api_base_url}/sendMessage",
                json={"chat_id": chat_id, "text": text[:4000]},
                timeout=30,
            )
            payload = response.json()
            if not payload.get("ok"):
                logger.error(f"Telegram sendMessage failed: {payload}")
                return False
            return True
        except Exception as e:
            logger.error(f"Telegram sendMessage failed: {e}", exc_info=True)
            return False
