from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


KOREAN_FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/malgun.ttf"),
    Path("C:/Windows/Fonts/malgunbd.ttf"),
    Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
    Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
    Path("/System/Library/Fonts/AppleGothic.ttf"),
]


def _register_korean_font() -> str:
    for font_path in KOREAN_FONT_CANDIDATES:
        if font_path.exists():
            font_name = "PillMateKorean"
            if font_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
            return font_name
    return "Helvetica"


def _styles(font_name: str) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "PillMateTitle",
            parent=base["Title"],
            fontName=font_name,
            fontSize=24,
            leading=30,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=4 * mm,
        ),
        "subtitle": ParagraphStyle(
            "PillMateSubtitle",
            parent=base["Normal"],
            fontName=font_name,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#64748b"),
            spaceAfter=7 * mm,
        ),
        "section": ParagraphStyle(
            "PillMateSection",
            parent=base["Heading2"],
            fontName=font_name,
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#0f172a"),
            spaceBefore=5 * mm,
            spaceAfter=3 * mm,
        ),
        "body": ParagraphStyle(
            "PillMateBody",
            parent=base["Normal"],
            fontName=font_name,
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#1f2933"),
        ),
        "center": ParagraphStyle(
            "PillMateCenter",
            parent=base["Normal"],
            alignment=TA_CENTER,
            fontName=font_name,
            fontSize=9.5,
            leading=13,
        ),
    }


def _p(value: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(str(value) if value is not None else "-", style)


def _table(
    title: str,
    items: list[dict[str, Any]],
    columns: list[tuple[str, str]],
    styles: dict[str, ParagraphStyle],
) -> list:
    elements = [Paragraph(title, styles["section"])]
    rows = [[_p(label, styles["body"]) for _, label in columns]]

    if items:
        for item in items:
            rows.append([_p(item.get(key, "-"), styles["body"]) for key, _ in columns])
    else:
        rows.append([_p("등록된 항목이 없습니다.", styles["center"])] + [""] * (len(columns) - 1))

    table = Table(rows, repeatRows=1, hAlign="LEFT")
    table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dbe3eb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    if not items:
        table_style.append(("SPAN", (0, 1), (-1, 1)))

    table.setStyle(TableStyle(table_style))
    elements.extend([table, Spacer(1, 4 * mm)])
    return elements


def _adherence_section(adherence: dict[str, Any], styles: dict[str, ParagraphStyle]) -> list:
    rows = [
        ["분석 기간", "복약 순응도", "예정 복약", "정시 복약", "누락"],
        [
            adherence.get("period", "-"),
            f"{adherence.get('rate', 0)}%",
            f"{adherence.get('scheduled_count', 0)}회",
            f"{adherence.get('taken_on_time_count', 0)}회",
            f"{adherence.get('missed_count', 0)}회",
        ],
    ]
    table = Table([[_p(cell, styles["center"]) for cell in row] for row in rows], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ecfeff")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#99f6e4")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return [
        Paragraph("복약 순응도", styles["section"]),
        table,
        Spacer(1, 3 * mm),
        Paragraph(adherence.get("summary", "-"), styles["body"]),
        Spacer(1, 4 * mm),
    ]


def generate_health_report_pdf(report_data: dict[str, Any]) -> bytes:
    font_name = _register_korean_font()
    styles = _styles(font_name)
    data = {
        **report_data,
        "generated_at": report_data.get("generated_at") or datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=17 * mm,
        bottomMargin=17 * mm,
        title="PillMate 건강 리포트",
    )

    user_label = data.get("user_name") or f"사용자 {data['user_id']}"
    elements = [
        Paragraph("PillMate 건강 리포트", styles["title"]),
        Paragraph(f"{user_label} · 사용자 ID: {data['user_id']} · 생성일: {data['generated_at']}", styles["subtitle"]),
    ]
    elements.extend(
        _table(
            "현재 복용 약 목록",
            data.get("current_medications", []),
            [("name", "약 이름"), ("dosage", "복용량"), ("frequency", "복용 주기"), ("purpose", "목적")],
            styles,
        )
    )
    elements.extend(
        _table(
            "영양제 목록",
            data.get("supplements", []),
            [("name", "영양제"), ("dosage", "복용량"), ("frequency", "복용 주기")],
            styles,
        )
    )
    elements.extend(_adherence_section(data["adherence"], styles))
    elements.extend(
        _table(
            "부작용 및 주의사항",
            data.get("warnings", []),
            [("level", "위험도"), ("description", "주의사항"), ("source", "근거")],
            styles,
        )
    )

    doc.build(elements)
    return buffer.getvalue()
