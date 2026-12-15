"""
Seed data for the clause library (Spec 08 task 3).

EVERY text below is a PLACEHOLDER. It is not legal wording and it was not reviewed by counsel.
Each clause is created with `legal_status="LEGAL_REVIEW_REQUIRED"` and starts with that marker,
so a rendered contract can never show it as final text. Counsel replaces the text in the admin
and sets the clause (and the template) to `approved`. Until then signing is refused (see
`contracts.sign`), unless the operator turns on CONTRACT_ALLOW_UNREVIEWED_SIGNING.

Variables are written as {name}. They are filled from the accepted proposal by `contracts`.
"""

from __future__ import annotations

MARK = "LEGAL_REVIEW_REQUIRED"
TEMPLATE_CODE = "SERVICES"

# (code, title_en, title_ar, required, variables, placeholder body en, placeholder body ar)
CLAUSES = [
    (
        "SCOPE",
        "Scope of work",
        "نطاق العمل",
        True,
        ["scope_summary"],
        "Scope: {scope_summary}",
        "النطاق: {scope_summary}",
    ),
    (
        "PRICE",
        "Price",
        "السعر",
        True,
        ["total_price", "currency"],
        "Total price: {total_price} {currency}.",
        "السعر الإجمالي: {total_price} {currency}.",
    ),
    (
        "MILESTONES",
        "Milestones and acceptance",
        "المراحل والقبول",
        True,
        ["milestone_count", "milestone_list"],
        "{milestone_count} milestone(s): {milestone_list}",
        "عدد المراحل {milestone_count}: {milestone_list}",
    ),
    (
        "TIMELINE",
        "Timeline",
        "الجدول الزمني",
        True,
        ["start_date", "timeline"],
        "Start: {start_date}. Timeline: {timeline}.",
        "البدء: {start_date}. المدة: {timeline}.",
    ),
    (
        "REVISIONS",
        "Revisions",
        "التعديلات",
        True,
        ["revisions"],
        "Revisions included per milestone: {revisions}.",
        "عدد التعديلات المشمولة لكل مرحلة: {revisions}.",
    ),
    (
        "PAYMENT_ESCROW",
        "Payment through USAM escrow",
        "الدفع عبر ضمان الدفع",
        True,
        [],
        "Payment is held in escrow and released on acceptance of each milestone.",
        "يُحتجز الدفع في الضمان ويُصرف عند قبول كل مرحلة.",
    ),
    (
        "IP_TRANSFER",
        "Intellectual property",
        "الملكية الفكرية",
        True,
        ["ip_transfer"],
        "IP transfer rule: {ip_transfer}.",
        "قاعدة نقل الملكية الفكرية: {ip_transfer}.",
    ),
    (
        "CHANGE_REQUESTS",
        "Changes to this contract",
        "تعديل هذا العقد",
        True,
        [],
        "Changes are made through a change request and a new version signed by both parties.",
        "تتم التعديلات عبر طلب تغيير ونسخة جديدة يوقعها الطرفان.",
    ),
    (
        "HOURLY",
        "Hourly billing",
        "الفوترة بالساعة",
        False,
        ["hourly_rate", "currency", "weekly_cap_hours"],
        "Rate: {hourly_rate} {currency} per hour. Weekly cap: {weekly_cap_hours} hours.",
        "السعر: {hourly_rate} {currency} للساعة. الحد الأسبوعي: {weekly_cap_hours} ساعة.",
    ),
    (
        "CONFIDENTIALITY",
        "Confidentiality",
        "السرية",
        False,
        [],
        "Both parties keep the other party's information confidential.",
        "يحافظ الطرفان على سرية معلومات الطرف الآخر.",
    ),
    (
        "TERMINATION",
        "Ending the contract",
        "إنهاء العقد",
        True,
        [],
        "Either party may end the contract as the platform terms allow.",
        "يجوز لأي طرف إنهاء العقد وفق ما تسمح به شروط المنصة.",
    ),
]


def seed(Template, Clause) -> None:
    """Create the placeholder template and clauses once. Safe to run again (get_or_create).

    Takes the model classes so a migration can pass the historical ones.
    """
    template, _ = Template.objects.get_or_create(
        code=TEMPLATE_CODE,
        version=1,
        defaults={
            "status": "draft",
            "note": f"{MARK}: placeholder wording only. Not approved by counsel.",
        },
    )
    for pos, (code, t_en, t_ar, required, variables, b_en, b_ar) in enumerate(CLAUSES):
        Clause.objects.get_or_create(
            template=template,
            code=code,
            version=1,
            defaults={
                "title_en": t_en,
                "title_ar": t_ar,
                "body_en": f"[{MARK}] {b_en}",
                "body_ar": f"[{MARK}] {b_ar}",
                "variables": variables,
                "required": required,
                "position": pos,
                "legal_status": MARK,
            },
        )
