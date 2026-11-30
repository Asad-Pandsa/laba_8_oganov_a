from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Blog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("title", models.CharField(max_length=200, verbose_name="Заголовок")),
                ("content", models.TextField(verbose_name="Содержание")),
                (
                    "image",
                    models.CharField(
                        blank=True,
                        max_length=255,
                        verbose_name="Фотография",
                    ),
                ),
                (
                    "likes",
                    models.PositiveIntegerField(default=0, verbose_name="Просмотры"),
                ),
            ],
            options={
                "ordering": ["title"],
                "verbose_name": "Статья о художнике",
                "verbose_name_plural": "Статьи о художниках",
            },
        ),
    ]
