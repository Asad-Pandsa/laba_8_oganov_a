"""Run the laba_8 Django tests and save their results in a Word document."""

import io
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import django
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from django.test.runner import DiscoverRunner


PROJECT_DIR = Path(__file__).resolve().parents[1]
REPORT_FILE = (
    Path(__file__).resolve().parent / "Отчет_по_тестированию_пользователей.docx"
)

sys.path.insert(0, str(PROJECT_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "user_site.settings")
django.setup()

TEST_OUTPUT_PATTERN = re.compile(
    r"^\s*(test_\w+)\s+\([^)]+\)\s+\.\.\.\s+(ok|FAIL|ERROR|skipped.*)$",
    re.MULTILINE,
)

SCENARIO_DESCRIPTIONS = {
    "test_homepage_lists_seeded_artists_and_photos": (
        "Главная страница показывает каталог и фотографии трех художников."
    ),
    "test_artist_detail_increments_view_count": (
        "Страница художника отображает статью и увеличивает число просмотров."
    ),
    "test_missing_artist_returns_404": (
        "Для отсутствующего художника возвращается ответ 404."
    ),
    "test_create_artist_article": "Авторизованный пользователь создает статью.",
    "test_update_artist_article": "Авторизованный пользователь редактирует статью.",
    "test_delete_artist_requires_confirmation_post": (
        "Удаление статьи выполняется только после POST-подтверждения."
    ),
    "test_anonymous_user_cannot_create_artist_article": (
        "Неавторизованный пользователь перенаправляется со страницы создания."
    ),
    "test_invalid_artist_article_is_not_saved": (
        "Некорректная статья не сохраняется в каталоге."
    ),
    "test_valid_registration_creates_and_authenticates_user": (
        "Успешная регистрация создает пользователя и выполняет вход."
    ),
    "test_invalid_registration_does_not_create_user": (
        "Некорректная регистрация не создает пользователя."
    ),
    "test_login_page_issues_captcha_in_session": (
        "Страница входа показывает CAPTCHA и сохраняет ответ в сессии."
    ),
    "test_correct_credentials_without_correct_captcha_are_rejected": (
        "Вход отклоняется при неправильном ответе CAPTCHA."
    ),
    "test_correct_captcha_and_credentials_authenticate_user": (
        "Правильные учетные данные и CAPTCHA выполняют вход."
    ),
    "test_captcha_is_one_time_and_rotated_after_failed_attempt": (
        "CAPTCHA одноразовая и заменяется после неудачной попытки входа."
    ),
    "test_anonymous_user_is_redirected_from_profile": (
        "Анонимный пользователь перенаправляется со страницы кабинета."
    ),
    "test_authenticated_user_can_view_personal_cabinet": (
        "Авторизованный пользователь видит данные личного кабинета."
    ),
    "test_logout_ends_authenticated_session": (
        "Выход завершает авторизованную сессию."
    ),
}


class ReportDiscoverRunner(DiscoverRunner):
    def __init__(self, *, output_stream, **kwargs):
        self.output_stream = output_stream
        super().__init__(**kwargs)

    def get_test_runner_kwargs(self):
        kwargs = super().get_test_runner_kwargs()
        kwargs["stream"] = self.output_stream
        return kwargs


def run_tests():
    output = io.StringIO()
    runner = ReportDiscoverRunner(
        verbosity=2,
        interactive=False,
        output_stream=output,
    )
    failures = runner.run_tests(["users.tests", "blog.tests"])
    test_results = TEST_OUTPUT_PATTERN.findall(output.getvalue())

    if not test_results:
        raise RuntimeError(
            "Не удалось получить результаты тестов. "
            f"Вывод Django:\n{output.getvalue()}"
        )

    return test_results, failures, output.getvalue()


def create_report(test_results, failures, test_output):
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)

    normal_style = document.styles["Normal"]
    normal_style.font.name = "Arial"
    normal_style.font.size = Pt(10)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run("Отчет о тестировании пользователей")
    title_run.bold = True
    title_run.font.size = Pt(20)
    title_run.font.color.rgb = RGBColor(31, 78, 121)

    date_paragraph = document.add_paragraph()
    date_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date_paragraph.add_run(f"Дата формирования: {datetime.now():%d.%m.%Y %H:%M}")

    passed = sum(status == "ok" for _, status in test_results)
    failed = sum(status in ("FAIL", "ERROR") for _, status in test_results)
    skipped = sum(status.startswith("skipped") for _, status in test_results)

    document.add_heading("1. Итоги тестирования", level=1)
    document.add_paragraph(
        f"Всего тестов: {len(test_results)}. Успешно: {passed}. "
        f"Ошибок и провалов: {failed}. Пропущено: {skipped}. "
        f"Ошибок по результату Django test runner: {failures}."
    )
    document.add_paragraph(
        "Проверены каталог и статьи о художниках, CRUD-операции и защита "
        "редактирования для авторизованных пользователей, регистрация, вход "
        "с CAPTCHA и личный кабинет."
    )

    document.add_heading("2. Результаты тест-кейсов", level=1)
    table = document.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, text in zip(
        table.rows[0].cells,
        ("№", "Проверяемый сценарий", "Тест", "Результат"),
    ):
        cell.text = text
        for run in cell.paragraphs[0].runs:
            run.bold = True

    for index, (test_name, status) in enumerate(test_results, start=1):
        result = "Успешно" if status == "ok" else status
        row = table.add_row().cells
        row[0].text = str(index)
        row[1].text = SCENARIO_DESCRIPTIONS.get(test_name, test_name)
        row[2].text = test_name
        row[3].text = result

    document.add_heading("3. Запуск тестов и отчета", level=1)
    document.add_paragraph(
        "Из папки laba_8 выполните: "
        "python documentation/generate_test_report.py"
    )
    document.add_paragraph(
        "Скрипт запускает наборы users.tests и blog.tests на временной "
        "тестовой базе данных Django и сохраняет отчет в documentation."
    )

    if failures:
        document.add_heading("4. Вывод тестового запуска", level=1)
        document.add_paragraph(test_output[-12000:])

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    document.save(REPORT_FILE)


def main():
    test_results, failures, test_output = run_tests()
    create_report(test_results, failures, test_output)
    passed = sum(status == "ok" for _, status in test_results)
    print(f"Отчет сохранен: {REPORT_FILE}")
    print(
        f"Тестов: {len(test_results)}, успешно: {passed}, "
        f"провалов/ошибок: {failures}."
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
