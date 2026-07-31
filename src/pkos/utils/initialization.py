import logging
import os
from typing import Tuple

import openai

from pkos.database.adapters import ConversationAdapters
from pkos.database.models import AiModelApi, ChatModel, KhojUser
from pkos.processor.conversation.utils import model_to_prompt_size, model_to_tokenizer
from pkos.utils.constants import (
    default_anthropic_chat_models,
    default_gemini_chat_models,
    default_ollama_base_url,
    default_ollama_chat_model,
    default_openai_chat_models,
)
from pkos.utils.helpers import is_env_var_true

logger = logging.getLogger(__name__)


def initialization(interactive: bool = True):
    def _create_admin_user():
        logger.info(
            "👩‍✈️ Setting up admin user. These credentials will allow you to configure your server at /server/admin."
        )
        if not interactive and (not os.getenv("PKOS_ADMIN_EMAIL") or not os.getenv("PKOS_ADMIN_PASSWORD")):
            logger.error(
                "🚨 Admin user cannot be created. Please set the PKOS_ADMIN_EMAIL, PKOS_ADMIN_PASSWORD environment variables or start server in interactive mode."
            )
            exit(1)
        email_addr = os.getenv("PKOS_ADMIN_EMAIL") or input("Email: ")
        password = os.getenv("PKOS_ADMIN_PASSWORD") or input("Password: ")
        admin_user = KhojUser.objects.create_superuser(email=email_addr, username=email_addr, password=password)
        logger.info(f"👩‍✈️ Created admin user: {admin_user.email}")

    def _setup_default_ollama_provider():
        """Set up Ollama as the default chat provider when no other chat model is configured.

        PSOK runs fully local: if no cloud API keys are provided, fall back to a local
        Ollama instance. Disable with PKOS_OLLAMA_DISABLE=true.
        """
        if is_env_var_true("PKOS_OLLAMA_DISABLE"):
            logger.info("🚫 PKOS_OLLAMA_DISABLE set. Skipping default Ollama chat provider setup.")
            return

        ollama_base_url = os.getenv("PKOS_OLLAMA_BASE_URL") or default_ollama_base_url
        ollama_chat_model = os.getenv("PKOS_OLLAMA_CHAT_MODEL") or default_ollama_chat_model

        logger.info(f"💬 Setting up default Ollama chat provider at {ollama_base_url}")
        ai_model_api = AiModelApi.objects.create(
            api_key="placeholder",
            name="Ollama",
            api_base_url=ollama_base_url,
        )

        ChatModel.objects.create(
            name=ollama_chat_model,
            friendly_name=ollama_chat_model,
            model_type=ChatModel.ModelType.OPENAI,
            max_prompt_size=model_to_prompt_size.get(ollama_chat_model, 10000),
            tokenizer=None,
            vision_enabled=False,
            ai_model_api=ai_model_api,
        )
        logger.info(f"🗣️ Default chat model set to {ollama_chat_model} served by Ollama")

    def _create_chat_configuration():
        logger.info(
            "🗣️ Configure chat models available to your server. You can always update these at /server/admin using your admin account"
        )

        openai_base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("PKOS_OLLAMA_BASE_URL")
        provider = (
            "Ollama"
            if openai_base_url and ("11434" in openai_base_url or "ollama" in openai_base_url.lower())
            else "OpenAI"
        )
        openai_api_key = os.getenv("OPENAI_API_KEY", "placeholder" if openai_base_url else None)
        default_chat_models = default_openai_chat_models
        if provider == "Ollama":
            default_chat_models = [os.getenv("PKOS_OLLAMA_CHAT_MODEL") or default_ollama_chat_model]
        if openai_base_url:
            # Get available chat models from OpenAI compatible API
            try:
                openai_client = openai.OpenAI(api_key=openai_api_key, base_url=openai_base_url)
                available_chat_models = [model.id for model in openai_client.models.list()]
                # Put the available default OpenAI models at the top
                known_available_models = [
                    model for model in default_openai_chat_models if model in available_chat_models
                ]
                other_available_models = [
                    model for model in available_chat_models if model not in known_available_models
                ]
                default_chat_models = known_available_models + other_available_models
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch {provider} chat models. Fallback to default models. Error: {str(e)}")

        # Set up OpenAI's online chat models
        _setup_chat_model_provider(
            ChatModel.ModelType.OPENAI,
            default_chat_models,
            default_api_key=openai_api_key,
            api_base_url=openai_base_url,
            vision_enabled=True,
            interactive=interactive,
            provider_name=provider,
        )

        # Set up Google's Gemini online chat models
        _setup_chat_model_provider(
            ChatModel.ModelType.GOOGLE,
            default_gemini_chat_models,
            default_api_key=os.getenv("GEMINI_API_KEY"),
            vision_enabled=True,
            interactive=interactive,
            provider_name="Google Gemini",
        )

        # Set up Anthropic's online chat models
        _setup_chat_model_provider(
            ChatModel.ModelType.ANTHROPIC,
            default_anthropic_chat_models,
            default_api_key=os.getenv("ANTHROPIC_API_KEY"),
            vision_enabled=True,
            interactive=interactive,
        )

        logger.info("🗣️ Chat model configuration complete")

    def _setup_chat_model_provider(
        model_type: ChatModel.ModelType,
        default_chat_models: list,
        default_api_key: str,
        interactive: bool,
        api_base_url: str = None,
        vision_enabled: bool = False,
        provider_name: str = None,
    ) -> Tuple[bool, AiModelApi]:
        supported_vision_models = (
            default_openai_chat_models + default_anthropic_chat_models + default_gemini_chat_models
        )
        provider_name = provider_name or model_type.name.capitalize()

        default_use_model = default_api_key is not None

        use_model_provider = (
            default_use_model if not interactive else input(f"Add {provider_name} chat models? (y/n): ") == "y"
        )

        if not use_model_provider:
            return False, None

        logger.info(f"️💬 Setting up your {provider_name} chat configuration")

        ai_model_api = None
        if interactive:
            user_api_key = input(f"Enter your {provider_name} API key (default: {default_api_key}): ")
            api_key = user_api_key if user_api_key != "" else default_api_key
        else:
            api_key = default_api_key
        ai_model_api = AiModelApi.objects.create(api_key=api_key, name=provider_name, api_base_url=api_base_url)

        if interactive:
            user_chat_models = input(
                f"Enter the {provider_name} chat models you want to use (default: {','.join(default_chat_models)}): "
            )
            chat_models = user_chat_models.split(",") if user_chat_models != "" else default_chat_models
            chat_models = [model.strip() for model in chat_models]
        else:
            chat_models = default_chat_models

        for chat_model in chat_models:
            default_max_tokens = model_to_prompt_size.get(chat_model)
            default_tokenizer = model_to_tokenizer.get(chat_model)
            vision_enabled = vision_enabled and chat_model in supported_vision_models

            chat_model_options = {
                "name": chat_model,
                "friendly_name": chat_model,
                "model_type": model_type,
                "max_prompt_size": default_max_tokens,
                "vision_enabled": vision_enabled,
                "tokenizer": default_tokenizer,
                "ai_model_api": ai_model_api,
            }

            ChatModel.objects.create(**chat_model_options)

        logger.info(f"🗣️ {provider_name} chat model configuration complete")
        return True, ai_model_api

    def _update_chat_model_options():
        """Update available chat models for OpenAI-compatible APIs"""
        try:
            # Get OpenAI configs with custom base URLs
            custom_configs = AiModelApi.objects.exclude(api_base_url__isnull=True)

            # Only enable for whitelisted provider names (i.e Ollama) for now
            # TODO: This is hacky. Will be replaced with more robust solution based on provider type enum
            custom_configs = custom_configs.filter(name__in=["Ollama"])

            for config in custom_configs:
                try:
                    # Create OpenAI client with custom base URL
                    openai_client = openai.OpenAI(api_key=config.api_key, base_url=config.api_base_url)

                    # Get available models
                    available_models = [model.id for model in openai_client.models.list()]

                    # Get existing chat model options for this config
                    existing_models = ChatModel.objects.filter(
                        ai_model_api=config, model_type=ChatModel.ModelType.OPENAI
                    )

                    # Add new models
                    for model_name in available_models:
                        if not existing_models.filter(name=model_name).exists():
                            ChatModel.objects.create(
                                name=model_name,
                                friendly_name=model_name,
                                model_type=ChatModel.ModelType.OPENAI,
                                max_prompt_size=model_to_prompt_size.get(model_name),
                                vision_enabled=model_name in default_openai_chat_models,
                                tokenizer=model_to_tokenizer.get(model_name),
                                ai_model_api=config,
                            )

                    # Remove models that are no longer available
                    existing_models.exclude(name__in=available_models).delete()

                except Exception as e:
                    logger.warning(f"Failed to update models for {config.name}: {str(e)}")

        except Exception as e:
            logger.error(f"Failed to update chat model options: {str(e)}")

    admin_user = KhojUser.objects.filter(is_staff=True).first()
    if admin_user is None:
        while True:
            try:
                _create_admin_user()
                break
            except Exception as e:
                logger.error(f"🚨 Failed to create admin user: {e}", exc_info=True)

    chat_config = ConversationAdapters.get_default_chat_model()
    if admin_user is None and chat_config is None:
        while True:
            try:
                _create_chat_configuration()
                break
            # Some environments don't support interactive input. We catch the exception and return if that's the case.
            # The admin can still configure their settings from the admin page.
            except EOFError:
                _setup_default_ollama_provider()
                break
            except Exception as e:
                logger.error(f"🚨 Failed to create chat configuration: {e}", exc_info=True)
    else:
        _update_chat_model_options()
        logger.info("🗣️ Chat model options updated")

    # PSOK default: if no chat model exists yet, fall back to a local Ollama provider
    if ChatModel.objects.count() == 0 and not os.getenv("OPENAI_API_KEY"):
        _setup_default_ollama_provider()

    # Update the default chat model if it doesn't match
    chat_config = ConversationAdapters.get_default_chat_model()
    env_default_chat_model = os.getenv("PKOS_DEFAULT_CHAT_MODEL")
    if not chat_config or not env_default_chat_model:
        return
    if chat_config.name != env_default_chat_model:
        chat_model = ConversationAdapters.get_chat_model_by_name(env_default_chat_model)
        if not chat_model:
            logger.error(
                f"🚨 Not setting default chat model. Chat model {env_default_chat_model} not found in existing chat model options."
            )
            return
        ConversationAdapters.set_default_chat_model(chat_model)
        logger.info(f"🗣️ Default chat model set to {chat_model.name} served by {chat_model.ai_model_api}")
