
from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


NAVY = HexColor("#17324D")
BLUE = HexColor("#2563EB")
GREEN = HexColor("#15803D")
LIGHT_GREEN = HexColor("#EAF5EE")
RED = HexColor("#B91C1C")
LIGHT_RED = HexColor("#FEF2F2")
GREY = HexColor("#64748B")
BORDER = HexColor("#D5DEE8")


def generate_report_pdf(session_id: int, comparison: dict) -> str:

    # ----------------------------------
    # Create Report File
    # ----------------------------------

    base_dir = Path(__file__).resolve().parents[2]

    report_dir = base_dir / "storage" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    file_path = report_dir / f"session_{session_id}_{timestamp}.pdf"

    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
    )

    # ----------------------------------
    # Styles
    # ----------------------------------

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        fontName="Helvetica-Bold",
        fontSize=21,
        leading=26,
        textColor=NAVY,
        spaceAfter=5,
    ))

    styles.add(ParagraphStyle(
        name="SectionTitle",
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=NAVY,
        spaceBefore=15,
        spaceAfter=8,
    ))

    styles.add(ParagraphStyle(
        name="BodyCustom",
        fontSize=9.5,
        leading=14,
        textColor=HexColor("#334155"),
    ))

    styles.add(ParagraphStyle(
        name="SmallCustom",
        fontSize=8.5,
        leading=12,
        textColor=HexColor("#334155"),
    ))

    styles.add(ParagraphStyle(
        name="TableHeader",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=colors.white,
    ))

    def para(value, style="SmallCustom"):
        return Paragraph(
            escape(str(value if value is not None else "")),
            styles[style],
        )

    def section(title):
        return Paragraph(title, styles["SectionTitle"])

    def make_table(rows, widths):

        table = Table(
            rows,
            colWidths=widths,
            repeatRows=1,
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                HexColor("#F1F5F9"),
            ]),
        ]))

        return table

    story = []

    vendors = comparison.get("vendors", [])
    requirements = comparison.get("requirements", [])

    if not vendors:
        raise ValueError("No vendor evaluation data available")

    procurement = comparison.get(
        "procurement_recommendation", {}
    ) or {}

    # ----------------------------------
    # Separate Eligible and Failed Vendors
    # ----------------------------------

    eligible_vendors = [
        vendor for vendor in vendors
        if vendor.get("eligibility_status") == "Eligible"
    ]

    failed_vendors = [
        vendor for vendor in vendors
        if vendor.get("eligibility_status") in (
            "Disqualified",
            "Insufficient Data",
        )
    ]

    eligible_vendors.sort(
        key=lambda vendor: (
            vendor.get("rank")
            if vendor.get("rank") is not None
            else 999999
        )
    )

    # ----------------------------------
    # Report Header
    # ----------------------------------

    story.append(Paragraph(
        "PROCUREMENT EVALUATION REPORT",
        styles["ReportTitle"],
    ))

    story.append(Paragraph(
        f"Session ID: {session_id} "
        f"&nbsp;&nbsp;&nbsp; "
        f"Date: {datetime.now().strftime('%d %B %Y')}",
        styles["BodyCustom"],
    ))

    story.append(Spacer(1, 15))

    # ----------------------------------
    # 01. Procurement Summary
    # ----------------------------------

    story.append(section("01. Procurement Summary"))

    summary_rows = [
        [para("Total Vendors", "TableHeader"),
         para("Eligible Vendors", "TableHeader"),
         para("Ineligible Vendors", "TableHeader")],

        [
            para(len(vendors)),
            para(len(eligible_vendors)),
            para(len(failed_vendors)),
        ],
    ]

    story.append(make_table(
        summary_rows,
        [58 * mm, 58 * mm, 58 * mm],
    ))

    story.append(Spacer(1, 10))

    # ----------------------------------
    # 02. Eligible Vendors
    # ----------------------------------

    story.append(section("02. Eligible Vendors"))

    if eligible_vendors:

        eligible_rows = [[
            para("Rank", "TableHeader"),
            para("Vendor Name", "TableHeader"),
            para("Overall Score", "TableHeader"),
        ]]

        for vendor in eligible_vendors:

            eligible_rows.append([
                para(vendor.get("rank")),
                para(vendor.get("vendor_name")),
                para(
                    f"{vendor.get('overall_score')}/100"
                    if vendor.get("overall_score") is not None
                    else "N/A"
                ),
            ])

        story.append(make_table(
            eligible_rows,
            [25 * mm, 105 * mm, 44 * mm],
        ))

    else:

        story.append(Paragraph(
            "<b>No eligible vendors found.</b> "
            "None of the evaluated vendors passed all mandatory "
            "procurement requirements.",
            styles["BodyCustom"],
        ))

    # ----------------------------------
    # 03. Why Other Vendors Failed
    # ----------------------------------

    story.append(section("03. Why Other Vendors Failed"))

    requirement_map = {
        requirement["id"]: requirement
        for requirement in requirements
    }

    if failed_vendors:

        for vendor in failed_vendors:

            story.append(Spacer(1, 5))

            story.append(Paragraph(
                f"<b>{escape(str(vendor.get('vendor_name', 'Unknown Vendor')))}</b>",
                styles["BodyCustom"],
            ))

            story.append(Spacer(1, 4))

            issues_found = False

            for result in vendor.get("requirement_results", []):

                requirement = requirement_map.get(
                    result.get("requirement_id")
                )

                if not requirement:
                    continue

                if not requirement.get("is_mandatory"):
                    continue

                status = (
                    result.get("result") or "unknown"
                ).strip().lower()

                if status == "pass":
                    continue

                issues_found = True

                requirement_name = requirement.get("name", "Requirement")

                expected = (
                    result.get("expected_value")
                    or requirement.get("expected_value")
                    or "Not specified"
                )

                actual = (
                    result.get("actual_value")
                    or "Not provided"
                )

                if status == "fail":

                    message = (
                        f"<b>{escape(str(requirement_name))}:</b> "
                        f"Vendor offered {escape(str(actual))}, "
                        f"but {escape(str(expected))} was required."
                    )

                else:

                    message = (
                        f"<b>{escape(str(requirement_name))}:</b> "
                        f"Information is missing or could not be verified. "
                        f"Required: {escape(str(expected))}."
                    )

                story.append(Paragraph(
                    f"&bull; {message}",
                    styles["SmallCustom"],
                ))

                story.append(Spacer(1, 3))

            if not issues_found:

                story.append(Paragraph(
                    "No mandatory requirement issue details were available.",
                    styles["SmallCustom"],
                ))

            story.append(Spacer(1, 10))

    else:

        story.append(Paragraph(
            "All evaluated vendors passed the mandatory requirements.",
            styles["BodyCustom"],
        ))

    # ----------------------------------
    # 04. Final Procurement Decision
    # ----------------------------------

    story.append(section("04. Final Procurement Decision"))

    if eligible_vendors:

        best_vendor = eligible_vendors[0]

        decision = (
            f"<b>Procurement can proceed with further consideration "
            f"of {escape(str(best_vendor.get('vendor_name')))}.</b><br/>"
            f"This vendor passed all mandatory requirements and "
            f"ranked first with a score of "
            f"{best_vendor.get('overall_score')}/100."
        )

        decision_background = LIGHT_GREEN
        decision_color = GREEN

    else:

        decision = (
            "<b>No vendor currently qualifies for this procurement.</b><br/>"
            "Request revised proposals from vendors or obtain the "
            "missing information before making a final decision."
        )

        decision_background = LIGHT_RED
        decision_color = RED

    decision_table = Table(
        [[Paragraph(
            decision,
            styles["BodyCustom"],
        )]],
        colWidths=[174 * mm],
    )

    decision_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), decision_background),
        ("BOX", (0, 0), (-1, -1), 0.8, decision_color),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))

    story.append(decision_table)

    # ----------------------------------
    # Footer
    # ----------------------------------

    def add_footer(canvas, doc):

        canvas.saveState()

        width, height = A4

        canvas.setStrokeColor(BORDER)

        canvas.line(
            18 * mm,
            15 * mm,
            width - 18 * mm,
            15 * mm,
        )

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)

        canvas.drawString(
            18 * mm,
            10 * mm,
            "PROCUREMENT INTELLIGENCE",
        )

        canvas.drawRightString(
            width - 18 * mm,
            10 * mm,
            f"Page {doc.page}",
        )

        canvas.restoreState()

    # ----------------------------------
    # Generate PDF
    # ----------------------------------

    doc.build(
        story,
        onFirstPage=add_footer,
        onLaterPages=add_footer,
    )

    return str(file_path)
