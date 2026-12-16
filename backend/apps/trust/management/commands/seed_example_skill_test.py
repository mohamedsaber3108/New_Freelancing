"""
Create one EXAMPLE skill test with three questions, so staff can see the authoring format in
Django admin. It is marked `is_example=True` and starts inactive: nobody can take it until staff
switch it on. It is not a real assessment; write real question banks in admin.

    python manage.py seed_example_skill_test --skill <skill key>
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.skills.models import Skill
from apps.trust.models import Question, SkillTest

TITLE = "EXAMPLE - format sample, not a real test"
QUESTIONS = [
    {
        "type": "mcq",
        "body": "EXAMPLE question: which HTTP status code means 'Not Found'?",
        "body_ar": "سؤال مثال: ما رمز حالة HTTP الذي يعني «غير موجود»؟",
        "options": [
            {"id": "a", "text": "200", "text_ar": "200"},
            {"id": "b", "text": "404", "text_ar": "404"},
            {"id": "c", "text": "500", "text_ar": "500"},
        ],
        "answer_key": ["b"],
    },
    {
        "type": "mcq",
        "body": "EXAMPLE question (several answers): which of these are HTTP methods?",
        "body_ar": "سؤال مثال (أكثر من إجابة): أيّ مما يلي طرق HTTP؟",
        "options": [
            {"id": "a", "text": "GET", "text_ar": "GET"},
            {"id": "b", "text": "SEND", "text_ar": "SEND"},
            {"id": "c", "text": "POST", "text_ar": "POST"},
        ],
        "answer_key": ["a", "c"],
    },
    {
        "type": "short",
        "body": "EXAMPLE question: what does the abbreviation HTML stand for?",
        "body_ar": "سؤال مثال: ما معنى الاختصار HTML؟",
        "options": [],
        "answer_key": ["HyperText Markup Language", "Hypertext Markup Language"],
    },
]


class Command(BaseCommand):
    help = "Create one inactive example skill test (3 questions) to show the authoring format."

    def add_arguments(self, parser):
        parser.add_argument("--skill", required=True, help="Skill key the example belongs to.")

    def handle(self, *args, **opts):
        skill = Skill.objects.filter(key=opts["skill"]).first()
        if skill is None:
            raise CommandError(f"No skill with key {opts['skill']!r}.")
        test, created = SkillTest.objects.get_or_create(
            skill=skill,
            version=1,
            defaults={
                "title": TITLE,
                "title_ar": "مثال - نموذج للتنسيق وليس اختبارًا حقيقيًا",
                "duration_min": 10,
                "pass_mark": 70,
                "question_count": 3,
                "is_active": False,
                "is_example": True,
            },
        )
        if not created:
            self.stdout.write("A version 1 test already exists for this skill; nothing changed.")
            return
        for q in QUESTIONS:
            Question.objects.create(test=test, **q)
        self.stdout.write(
            f"Created inactive example test {test.uuid} with {len(QUESTIONS)} questions."
        )
