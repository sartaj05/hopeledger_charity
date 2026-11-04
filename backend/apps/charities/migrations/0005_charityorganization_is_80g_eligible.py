from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("charities", "0004_charityverificationdocument")]
    operations = [migrations.AddField(model_name="charityorganization", name="is_80g_eligible", field=models.BooleanField(default=False))]
