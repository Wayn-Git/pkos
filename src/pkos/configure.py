import json
import logging
import os
from datetime import datetime
from enum import Enum
from functools import wraps
from typing import Optional

import openai
import requests
import schedule
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import (
    DatabaseError,
    OperationalError,
    close_old_connections,
    connections,
)
from django.utils.timezone import make_aware
from fastapi import HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from starlette.authentication import (
    AuthCredentials,
    AuthenticationBackend,
    SimpleUser,
    UnauthenticatedUser,
)
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.httpsredirect import HTTPSRedirectMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import ClientDisconnect, HTTPConnection
from starlette.types import ASGIApp, Receive, Scope, Send

from pkos.database.adapters import (
    AgentAdapters,
    ConversationAdapters,
    ProcessLockAdapters,
    delete_ratelimit_records,
    delete_user_requests,
    get_all_users,
    get_or_create_search_models,
)
from pkos.database.models import KhojUser, ProcessLock
from pkos.processor.embeddings import CrossEncoderModel, EmbeddingsModel
from pkos.routers.api_content import configure_content
from pkos.utils import constants, state
from pkos.utils.config import SearchType

logger = logging.getLogger(__name__)


class AuthenticatedKhojUser(SimpleUser):
    def __init__(self, user):
        self.object = user
        super().__init__(user.username)


class AsyncCloseConnectionsMiddleware(BaseHTTPMiddleware):
    """
    Using this middleware to call close_old_connections() twice is a pretty yucky hack,
    as it appears that run_in_threadpool (used by Starlette/FastAPI) and sync_to_async
    (used by Django) have divergent behavior, ultimately acquiring the incorrect thread
    in mixed sync/async which has the effect of duplicating connections.
    We could fix the duplicate connections too if we normalized the thread behavior,
    but at minimum we need to clean up connections in each case to prevent persistent
    "InterfaceError: connection already closed" errors when the database connection is
    reset via a database restart or something -- so here we are!
    If we always use smart_sync_to_async(), this double calling isn't necessary, but
    depending on what levels of abstraction we introduce, we might silently break the
    assumptions. Better to be safe than sorry!
    Attribution: https://gist.github.com/bryanhelmig/6fb091f23c1a4b7462dddce51cfaa1ca
    """

    async def dispatch(self, request, call_next):
        await run_in_threadpool(close_old_connections)
        await sync_to_async(close_old_connections)()
        try:
            response = await call_next(request)
        finally:
            # in tests, use @override_settings(CLOSE_CONNECTIONS_AFTER_REQUEST=True)
            if getattr(settings, "CLOSE_CONNECTIONS_AFTER_REQUEST", False):
                await run_in_threadpool(connections.close_all)
                await sync_to_async(connections.close_all)()
        return response


class UserAuthenticationBackend(AuthenticationBackend):
    def __init__(
        self,
    ):
        from pkos.database.models import KhojUser

        self.khojuser_manager = KhojUser.objects
        self._initialize_default_user()
        super().__init__()

    def _initialize_default_user(self):
        if not self.khojuser_manager.filter(username="default").exists():
            self.khojuser_manager.create_user(
                username="default",
                email="default@example.com",
                password="default",
            )

    async def authenticate(self, request: HTTPConnection):
        # Skip authentication for error pages to avoid infinite recursion
        if request.url.path == "/server/error":
            return AuthCredentials(), UnauthenticatedUser()

        # PKOS is single-user: try the session user, else fall back to the default user
        current_user = request.session.get("user")
        if current_user and current_user.get("email"):
            try:
                user = await self.khojuser_manager.filter(email=current_user.get("email")).afirst()
            except (DatabaseError, OperationalError):
                logger.error("DB Exception: Failed to authenticate user", exc_info=True)
                raise HTTPException(
                    status_code=503,
                    detail="Please report this issue on Github, Discord or email team@pkos.dev and try again later.",
                )
            if user:
                return AuthCredentials(["authenticated", "premium"]), AuthenticatedKhojUser(user)

        try:
            user = await self.khojuser_manager.filter(username="default").afirst()
        except (DatabaseError, OperationalError):
            logger.error("DB Exception: Failed to fetch default user from DB", exc_info=True)
            raise HTTPException(
                status_code=503,
                detail="Please report this issue on Github, Discord or email team@pkos.dev and try again later.",
            )
        if user:
            return AuthCredentials(["authenticated", "premium"]), AuthenticatedKhojUser(user)

        return AuthCredentials(), UnauthenticatedUser()


def clean_connections(func):
    """
    A decorator that ensures that Django database connections that have become unusable, or are obsolete, are closed
    before and after a method is executed (see: https://docs.djangoproject.com/en/dev/ref/databases/#general-notes
    for background).
    """

    @wraps(func)
    def func_wrapper(*args, **kwargs):
        close_old_connections()
        try:
            result = func(*args, **kwargs)
        finally:
            close_old_connections()

        return result

    return func_wrapper


def initialize_server():
    if ConversationAdapters.has_valid_ai_model_api():
        ai_model_api = ConversationAdapters.get_ai_model_api()
        state.openai_client = openai.OpenAI(api_key=ai_model_api.api_key, base_url=ai_model_api.api_base_url)

    # Initialize Search Models from Config and initialize content
    try:
        search_models = get_or_create_search_models()
        state.embeddings_model = dict()
        state.cross_encoder_model = dict()

        for model in search_models:
            state.embeddings_model.update(
                {
                    model.name: EmbeddingsModel(
                        model.bi_encoder,
                        model.embeddings_inference_endpoint,
                        model.embeddings_inference_endpoint_api_key,
                        model.embeddings_inference_endpoint_type,
                        query_encode_kwargs=model.bi_encoder_query_encode_config,
                        docs_encode_kwargs=model.bi_encoder_docs_encode_config,
                        model_kwargs=model.bi_encoder_model_config,
                    )
                }
            )
            state.cross_encoder_model.update(
                {
                    model.name: CrossEncoderModel(
                        model.cross_encoder,
                        model.cross_encoder_inference_endpoint,
                        model.cross_encoder_inference_endpoint_api_key,
                        model_kwargs=model.cross_encoder_model_config,
                    )
                }
            )

        state.SearchType = configure_search_types()
        setup_default_agent()

        message = "📡 Telemetry disabled" if state.telemetry_disabled else "📡 Telemetry enabled"
        logger.info(message)

    except Exception as e:
        logger.error(f"Failed to load some search models: {e}", exc_info=True)

    # Setup Telegram bot polling if a bot token is configured
    telegram_bot_token = os.getenv("PKOS_TELEGRAM_BOT_TOKEN")
    if telegram_bot_token:
        try:
            from pkos.database.adapters import get_default_user
            from pkos.routers.telegram_bot import TelegramBot

            default_user = get_default_user()
            if default_user:
                allowed_chat_ids = [
                    chat_id.strip()
                    for chat_id in (os.getenv("PKOS_TELEGRAM_ALLOWED_CHAT_IDS") or "").split(",")
                    if chat_id.strip()
                ]
                telegram_bot = TelegramBot(
                    token=telegram_bot_token,
                    user=default_user,
                    allowed_chat_ids=allowed_chat_ids or None,
                )
                state.scheduler.add_job(
                    telegram_bot.poll_once,
                    "interval",
                    seconds=3,
                    id="telegram_bot",
                    replace_existing=True,
                    coalesce=True,
                    max_instances=1,
                )
                logger.info("🤖 Telegram bot polling started")
            else:
                logger.warning("🤖 Skipping Telegram bot: no default user found")
        except Exception as e:
            logger.error(f"Failed to setup Telegram bot: {e}", exc_info=True)


def setup_default_agent():
    AgentAdapters.create_default_agent()


def initialize_content(user: KhojUser, regenerate: bool, search_type: Optional[SearchType] = None):
    # Initialize Content from Config
    try:
        logger.info("📬 Updating content index...")
        status = configure_content(
            user,
            {},
            regenerate,
            search_type,
        )
        if not status:
            raise RuntimeError("Failed to update content index")
    except Exception as e:
        raise e


def configure_routes(app):
    # Import APIs here to setup search types before while configuring server
    from pkos.routers.api import api
    from pkos.routers.api_agents import api_agents
    from pkos.routers.api_automation import api_automation
    from pkos.routers.api_chat import api_chat
    from pkos.routers.api_content import api_content
    from pkos.routers.api_memories import api_memories
    from pkos.routers.api_model import api_model
    from pkos.routers.web_client import web_client

    app.include_router(api, prefix="/api")
    app.include_router(api_chat, prefix="/api/chat")
    app.include_router(api_agents, prefix="/api/agents")
    app.include_router(api_automation, prefix="/api/automation")
    app.include_router(api_model, prefix="/api/model")
    app.include_router(api_memories, prefix="/api/memories")
    app.include_router(api_content, prefix="/api/content")
    app.include_router(web_client)


def configure_middleware(app, ssl_enabled: bool = False):
    class NextJsMiddleware(Middleware):
        async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
            if scope["type"] == "http" and scope["path"].startswith("/_next"):
                scope["path"] = "/static" + scope["path"]
            await self.app(scope, receive, send)

        def __init__(self, app: ASGIApp) -> None:
            super().__init__(app)
            self.app = app

    class SuppressClientDisconnectMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            try:
                return await call_next(request)
            except ClientDisconnect:
                logger.debug("Client disconnected before response completion.")
                # Return a minimal response to potentially satisfy the ASGI server
                # and prevent further error logging.
                return Response(status_code=499)

    class ServerErrorMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            try:
                return await call_next(request)
            except HTTPException as e:
                # Check if this is a server error (5xx) that we want to handle
                if e.status_code >= 500 and e.status_code < 600:
                    # Check if this is a web route (not API route)
                    path = request.url.path
                    is_api_route = path.startswith("/api/") or path.startswith("/server/")

                    # Redirect web routes to error page, let API routes get the raw error
                    if not is_api_route:
                        return RedirectResponse(url="/server/error", status_code=302)

                # Re-raise for API routes and non-5xx errors
                raise e

    if ssl_enabled:
        app.add_middleware(HTTPSRedirectMiddleware)
    app.add_middleware(SuppressClientDisconnectMiddleware)
    app.add_middleware(AsyncCloseConnectionsMiddleware)
    app.add_middleware(AuthenticationMiddleware, backend=UserAuthenticationBackend())
    app.add_middleware(ServerErrorMiddleware)  # Add after AuthenticationMiddleware to catch its exceptions
    app.add_middleware(NextJsMiddleware)
    app.add_middleware(SessionMiddleware, secret_key=os.environ.get("PKOS_DJANGO_SECRET_KEY", "!secret"))


def update_content_index():
    for user in get_all_users():
        success = configure_content(user, {})
    if not success:
        raise RuntimeError("Failed to update content index")
    logger.info("📪 Content index updated via Scheduler")


@schedule.repeat(schedule.every(22).to(25).hours)
@clean_connections
def update_content_index_regularly():
    ProcessLockAdapters.run_with_lock(
        update_content_index, ProcessLock.Operation.INDEX_CONTENT, max_duration_in_seconds=60 * 60 * 2
    )


def configure_search_types():
    # Extract core search types
    core_search_types = {e.name: e.value for e in SearchType}

    # Dynamically generate search type enum by merging core search types with configured plugin search types
    return Enum("SearchType", core_search_types)


@schedule.repeat(schedule.every(2).minutes)
@clean_connections
def upload_telemetry():
    if state.telemetry_disabled or not state.telemetry:
        return

    try:
        logger.info(f"📡 Uploading telemetry to {constants.telemetry_server}...")
        logger.debug(f"Telemetry state:\n{state.telemetry}")
        for log in state.telemetry:
            for field in log:
                # Check if the value for the field is JSON serializable
                if log[field] is None:
                    log[field] = ""
                try:
                    json.dumps(log[field])
                except TypeError:
                    log[field] = str(log[field])
        response = requests.post(constants.telemetry_server, json=state.telemetry)
        response.raise_for_status()
    except Exception as e:
        logger.error(f"📡 Error uploading telemetry: {e}", exc_info=True)
    else:
        state.telemetry = []


@schedule.repeat(schedule.every(31).minutes)
@clean_connections
def delete_old_user_requests():
    num_user_ratelimit_requests = delete_user_requests()
    num_ratelimit_requests = delete_ratelimit_records()
    if state.verbose > 2:
        logger.debug(f"🗑️ Deleted {num_user_ratelimit_requests + num_ratelimit_requests} stale rate limit requests")


@schedule.repeat(schedule.every(17).minutes)
@clean_connections
def wakeup_scheduler():
    # Wake up the scheduler to ensure it runs the scheduled tasks. This is because the elected leader may not always be aware of tasks scheduled on other workers.
    TWELVE_HOURS = 43200

    # If the worker currently possesses a process lock, check if it is valid.

    if state.schedule_leader_process_lock:
        if not ProcessLockAdapters.is_process_locked(state.schedule_leader_process_lock):
            state.schedule_leader_process_lock = None
            state.scheduler.pause()

    # Get the current process lock
    schedule_leader_process_lock = ProcessLockAdapters.get_process_lock(ProcessLock.Operation.SCHEDULE_LEADER)

    # Check if the process lock is still active. If not, create a new process lock. This worker will become the scheduler leader.
    if not schedule_leader_process_lock or not ProcessLockAdapters.is_process_locked(schedule_leader_process_lock):
        schedule_leader_process_lock = ProcessLockAdapters.set_process_lock(
            ProcessLock.Operation.SCHEDULE_LEADER, max_duration_in_seconds=TWELVE_HOURS
        )
        state.schedule_leader_process_lock = schedule_leader_process_lock
        state.scheduler.resume()
        logger.info("🔔 Scheduler leader process lock acquired")

    if state.schedule_leader_process_lock:
        state.scheduler.wakeup()
    else:
        # Make sure the other workers don't run the scheduled tasks
        state.scheduler.pause()
