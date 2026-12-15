from decimal import Decimal

from django.db import migrations, models

# Default taken, from spec 06 requirement 4: "by plan (Individual 5%, Business 3%, as published)".
# The values come from the spec itself, not from the owner. Owner may change them in the admin.
PLAN_ROWS = (("individual", Decimal("5.00")), ("business", Decimal("3.00")))


def seed_plan_rows(apps, schema_editor):
    FeeSchedule = apps.get_model("finance", "FeeSchedule")
    base = FeeSchedule.objects.filter(is_active=True, plan="").order_by("-created_at").first()
    for plan, pct in PLAN_ROWS:
        if FeeSchedule.objects.filter(plan=plan).exists():
            continue
        FeeSchedule.objects.create(
            name=plan,
            plan=plan,
            platform_fee_pct=pct,
            currency=base.currency if base else "EGP",
            note="from spec, owner may change (spec 06 requirement 4)",
        )


class Migration(migrations.Migration):
    dependencies = [("finance", "0012_paymentintent_consultation_ref")]
    operations = [
        migrations.AddField(
            model_name="feeschedule",
            name="plan",
            field=models.CharField(blank=True, db_index=True, default="", max_length=16),
        ),
        migrations.RunPython(seed_plan_rows, migrations.RunPython.noop),
    ]
