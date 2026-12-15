"""Spec 07 task 6: contact masking (no database needed)."""

import pytest

from apps.realtime.masking import MASK, mask_text

pytestmark = pytest.mark.unit


def kinds(text):
    return [f["kind"] for f in mask_text(text)[1]]


@pytest.mark.parametrize(
    "text",
    [
        "call me 01012345678 now",
        "+20 101 234 5678",
        "٠١٠١٢٣٤٥٦٧٨",  # Arabic-Indic digits
        "رقمي ۰۱۰۱۲۳۴۵۶۷۸",  # Persian digits
        "0 1 0 1 2 3 4 5 6 7 8",  # spaced digits
        "010-1234-5678",
        "010.1234.5678",
        "zero one zero one two three four five six seven eight",
        "صفر واحد صفر واحد اتنين تلاتة اربعة خمسة ستة سبعة تمانية",
        "صفر واحد صفر واحد اثنين ثلاثة أربعة خمسة ستة سبعة ثمانية",
        "0 1 0 واحد اتنين 3 4 خمسة 6 7 8",  # mixed digits and words
    ],
)
def test_phone_numbers_are_masked(text):
    masked, findings = mask_text(text)
    assert findings and findings[0]["kind"] in {"phone", "app"}
    assert MASK in masked
    assert not any(ch.isdigit() for ch in masked.replace(MASK, "")) or "رقمي" in text


@pytest.mark.parametrize(
    "text, kind",
    [
        ("mail me at sara@example.com please", "email"),
        ("sara at gmail dot com", "email"),
        ("sara (at) gmail (dot) com", "email"),
        ("see https://example.com/x", "link"),
        ("wa.me/201012345678", "link"),
        ("t.me/someone", "link"),
        ("my site is example.io", "link"),
        ("add me @sara_dev", "handle"),
        ("كلمني على واتس", "app"),
        ("let's move to WhatsApp", "app"),
        ("ابعتلي على تليجرام", "app"),
        ("pay me outside the platform", "payment"),
        ("ادفعلي بره المنصة", "payment"),
        ("حول على فودافون كاش", "payment"),
        ("send it by InstaPay", "payment"),
        ("my IBAN is below", "payment"),
    ],
)
def test_other_contact_kinds(text, kind):
    assert kind in kinds(text)


@pytest.mark.parametrize(
    "text",
    [
        "Hello, I can deliver in 5 days for 3000 EGP.",
        "أقدر أسلم الشغل في 5 أيام بسعر 3000 جنيه",
        "The deadline is 2026-01-15.",
        "Meeting on 15/01/2026 at 10:30",
        "I need one logo and two banners",
        "عايز ثلاثة تصميمات",
        "Order #12345 is ready",
        "1 000 EGP",
        "",
    ],
)
def test_normal_text_is_left_alone(text):
    assert mask_text(text) == (text, [])


def test_findings_hold_offsets_not_the_value():
    text = "x 01012345678 y"
    masked, findings = mask_text(text)
    assert masked == f"x {MASK} y"
    assert findings == [{"kind": "phone", "start": 2, "end": 13}]
    assert "01012345678" not in str(findings)


def test_two_contacts_in_one_message():
    masked, findings = mask_text("a@b.com or 01012345678")
    assert masked == f"{MASK} or {MASK}"
    assert [f["kind"] for f in findings] == ["email", "phone"]
