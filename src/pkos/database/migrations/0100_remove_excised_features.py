# Generated manually. Removes models and fields from features excised during PSOK extraction:
# Google auth (GoogleUser), API-token auth (KhojApiUser), billing/subscriptions (Subscription),
# ClientApplication OAuth, Notion sync, speech-to-text, text-to-image and voice model configs,
# and operator/MCP server support (McpServer).

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("database", "0099_usermemory"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="conversation",
            name="client",
        ),
        migrations.DeleteModel(
            name="ClientApplication",
        ),
        migrations.DeleteModel(
            name="GoogleUser",
        ),
        migrations.DeleteModel(
            name="KhojApiUser",
        ),
        migrations.DeleteModel(
            name="McpServer",
        ),
        migrations.DeleteModel(
            name="NotionConfig",
        ),
        migrations.DeleteModel(
            name="SpeechToTextModelOptions",
        ),
        migrations.DeleteModel(
            name="Subscription",
        ),
        migrations.DeleteModel(
            name="TextToImageModelConfig",
        ),
        migrations.DeleteModel(
            name="UserTextToImageModelConfig",
        ),
        migrations.DeleteModel(
            name="UserVoiceModelConfig",
        ),
        migrations.DeleteModel(
            name="VoiceModelOption",
        ),
    ]
