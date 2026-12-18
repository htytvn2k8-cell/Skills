"""Vietnamese / English label table for the pre-flight language gate (U4)."""
from __future__ import annotations

LABELS = {
    "en": {
        "Analysis Report": "Analysis Report",
        "Executive Summary": "Executive Summary",
        "Inputs & Scope": "Inputs & Scope",
        "Evidence Collected": "Evidence Collected",
        "Analysis / Scorecard": "Analysis / Scorecard",
        "Action / Control Plan": "Action / Control Plan",
        "Academic Evidence": "Academic & Research Evidence",
        "Disclosure / Limitations": "Disclosure / Limitations",
        "Recommendation / Conclusion": "Recommendation / Conclusion",
        "Post-Execution Gate Checklist": "Post-Execution Gate Checklist",
        "Verdict": "Verdict",
        "Confirmed Cheat/Exploit": "Confirmed Cheat/Exploit",
        "Suspicious (needs review)": "Suspicious (needs review)",
        "No Evidence": "No Evidence",
        "Inconclusive": "Inconclusive",
        "Key Risks": "Key Risks",
        "Evidence Chain": "Evidence Chain",
        "Recommended Actions": "Recommended Actions",
        "LIMITATION NOTICE": "LIMITATION NOTICE",
    },
    "vi": {
        "Analysis Report": "Bao cao phan tich",
        "Executive Summary": "Tom tat tong quan",
        "Inputs & Scope": "Dau vao & Pham vi",
        "Evidence Collected": "Bang chung thu thap",
        "Analysis / Scorecard": "Phan tich / Bang diem",
        "Action / Control Plan": "Ke hoach hanh dong",
        "Academic Evidence": "Bang chung hoc thuat",
        "Disclosure / Limitations": "Cong bo / Gioi han phan tich",
        "Recommendation / Conclusion": "Ket luan / Khuyen nghi",
        "Post-Execution Gate Checklist": "Danh sach kiem tra khl",
        "Verdict": "Ket luan",
        "Confirmed Cheat/Exploit": "Xac nhan gian lan/lo hong",
        "Suspicious (needs review)": "Nghi ngo (can xem xet)",
        "No Evidence": "Khong co bang chung",
        "Inconclusive": "Chua du co so ket luan",
        "Key Risks": "Rui ro chinh",
        "Evidence Chain": "Chuoi bang chung",
        "Recommended Actions": "Hanh dong de xuat",
        "LIMITATION NOTICE": "CAN BAO GIOI HAN",
    },
}


def label(key: str, lang: str = "en") -> str:
    table = LABELS.get(lang, LABELS["en"])
    return table.get(key, key)