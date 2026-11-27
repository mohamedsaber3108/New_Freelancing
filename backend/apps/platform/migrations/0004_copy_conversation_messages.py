"""Copy Conversation.messages (JSON list) into the Message table. MS-01, step 2 of 2.

Safe by design:
- The JSON column is never changed or emptied by the forward step.
- The forward step is repeatable: a conversation that already has copied rows is skipped.
- It checks the counts at the end. A mismatch raises, and the whole migration rolls back
  (PostgreSQL runs a migration in one transaction).
- Reverse: rows made after the copy (legacy is NULL) are appended back to the JSON list,
  so reversing and then dropping the table loses no message.
"""

from django.db import migrations


def _as_dict(item):
    # Every copied row keeps a non-null `legacy` dict, so copied and new rows stay apart.
    return item if isinstance(item, dict) else {"body": str(item)}


def copy_forward(apps, schema_editor):
    Conversation = apps.get_model("platform_shared", "Conversation")
    Message = apps.get_model("platform_shared", "Message")
    total_json = 0
    for conv in Conversation.objects.all().iterator():
        items = conv.messages if isinstance(conv.messages, list) else []
        total_json += len(items)
        if Message.objects.filter(conversation=conv, legacy__isnull=False).exists():
            continue
        rows = []
        for item in items:
            d = _as_dict(item)
            rows.append(
                Message(
                    conversation=conv,
                    author=str(d.get("author", ""))[:255],
                    author_role=str(d.get("authorRole", ""))[:64],
                    body=str(d.get("body", "")),
                    legacy=d,
                )
            )
        Message.objects.bulk_create(rows, batch_size=1000)
    copied = Message.objects.filter(legacy__isnull=False).count()
    if copied != total_json:
        raise RuntimeError(f"message copy mismatch: rows {copied}, json items {total_json}")


def copy_backward(apps, schema_editor):
    Conversation = apps.get_model("platform_shared", "Conversation")
    Message = apps.get_model("platform_shared", "Message")
    for conv in Conversation.objects.filter(rows__legacy__isnull=True).distinct():
        extra = [
            {
                "id": str(m.uuid),
                "author": m.author,
                "authorRole": m.author_role,
                "at": m.created_at.isoformat(),
                "body": m.body,
                "mine": False,
            }
            for m in Message.objects.filter(conversation=conv, legacy__isnull=True)
        ]
        conv.messages = (conv.messages if isinstance(conv.messages, list) else []) + extra
        conv.save(update_fields=["messages"])


class Migration(migrations.Migration):
    dependencies = [("platform_shared", "0003_message")]
    operations = [migrations.RunPython(copy_forward, copy_backward)]
