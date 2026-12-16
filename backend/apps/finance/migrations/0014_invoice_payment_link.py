import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("finance", "0013_feeschedule_plan")]
    operations = [
        migrations.AddField(
            model_name="invoice",
            name="payment_link",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="invoices",
                to="finance.paymentlink",
            ),
        ),
    ]
