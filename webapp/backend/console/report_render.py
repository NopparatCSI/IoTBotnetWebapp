"""Render frozen report values without templates that can fetch URLs or execute markup."""

import csv
import hashlib
import io

from .store import APP
FONT_PATH = APP / "frontend/public/fonts/NotoSansThai.ttf"


def template_metadata():
    return {"layout_version": 1, "font": "Noto Sans Thai", "font_sha256": hashlib.sha256(FONT_PATH.read_bytes()).hexdigest()}

CSV_COLUMNS = (
    "snapshot_time", "snapshot_sha256", "source_kind", "source_id", "source_revision",
    "analysis_id", "dataset_name", "dataset_source", "dataset_sha256", "row_index",
    "model", "bundle_id", "model_sha256", "decision", "attack_score", "cutoff",
    "closed_set_label", "gated_label", "review_state", "review_disposition",
)


def safe_cell(value):
    if isinstance(value, str) and (
        value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
    ):
        return "'" + value
    return value


def render_csv(snapshot, snapshot_hash):
    case_scope = None
    if snapshot["source_kind"] == "case":
        frozen_rows = snapshot.get("case_csv_rows")
        if not frozen_rows:
            raise ValueError("Case CSV requires frozen warning rows")
        case_scope = {(analysis_id, row_index) for analysis_id, row_index in frozen_rows}
        if len(case_scope) != len(frozen_rows):
            raise ValueError("Duplicate case CSV rows")
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(CSV_COLUMNS)
    for analysis in snapshot["analyses"]:
        for row in analysis["rows"]:
            if case_scope is not None:
                row_key = (analysis["id"], row["row_index"])
                if row_key not in case_scope:
                    continue
                case_scope.remove(row_key)
            for run in analysis["runs"]:
                prediction = row["models"][run["family"]]
                bundle = run["snapshot"]
                task = row["task"] or {}
                writer.writerow(map(safe_cell, (
                    snapshot["created_at"], snapshot_hash, snapshot["source_kind"], snapshot["source_id"],
                    snapshot["source_revision"], analysis["id"], analysis["dataset"]["name"],
                    analysis["dataset"]["source"], analysis["dataset"]["sha256"], row["row_index"],
                    run["family"], bundle["id"], bundle["model_sha256"],
                    ("alert" if prediction["is_alert"] else "no_alert") if prediction else "unavailable",
                    prediction["attack_score"] if prediction else None,
                    prediction["threshold"] if prediction else bundle["threshold"],
                    prediction["closed_set_label"] if prediction else None,
                    prediction["gated_label"] if prediction else None,
                    task.get("state"), task.get("disposition"),
                )))
    if case_scope:
        raise ValueError("Some case CSV rows are missing from the frozen analysis")
    return stream.getvalue().encode("utf-8-sig")


def render_pdf(snapshot, snapshot_hash):
    from fpdf import FPDF
    from fpdf.fonts import FontFace

    class Report(FPDF):
        def footer(self):
            self.set_y(-13)
            self.set_font("Thai", size=9)
            self.cell(0, 5, f"IoT Sentinel  •  {self.page_no()}", align="R")

    pdf = Report()
    pdf.set_margins(17, 16, 17)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_font("Thai", fname=FONT_PATH)
    pdf.set_text_shaping(True)
    pdf.set_title("IoT Sentinel")
    pdf.add_page()
    table_heading = FontFace(fill_color=(231, 240, 252), color=(19, 34, 57))

    def line(text, size=11):
        pdf.set_font("Thai", size=size)
        pdf.multi_cell(0, 6 if size < 16 else 10, str(text), align="L", new_x="LMARGIN", new_y="NEXT")

    line("รายงานทบทวนความปลอดภัย IoT", 20)
    line(f"เวลาสร้างภาพรวม {snapshot['created_at']}")
    line(f"รุ่นรายงาน 1   SHA-256 {snapshot_hash}", 9)
    if snapshot.get("template"):
        line(f"ฟอนต์ {snapshot['template']['font']}   SHA-256 {snapshot['template']['font_sha256']}", 8)
    line("เวลาที่แสดงเป็นเวลาระบบ ข้อมูลชุดนี้ไม่มีป้ายกำกับที่ยืนยันแล้ว จึงไม่แสดงตัวชี้วัดความแม่นยำ")
    case = snapshot.get("case")
    if case:
        pdf.ln(3)
        line(case["title"], 16)
        line(f"เคส {case['id']}  รุ่น {case['revision']}  สถานะ {case['status']}")
        line(case["description"])
        line("ผู้รับผิดชอบ " + (case["assignee_name"] or "รอมอบหมาย"))
        if case["resolution_summary"]:
            line("ผลทบทวน " + case["resolution_summary"])
        for event in case["events"]:
            detail = event["payload"].get("note") or event["payload"].get("reason")
            line(f"รุ่น {event['revision']}  {event['event_type']}  {event['created_at']}", 10)
            if detail:
                line(detail)
    for analysis in snapshot["analyses"]:
        pdf.ln(4)
        line(analysis["dataset"]["name"], 16)
        line(f"งาน {analysis['id']}  แหล่งข้อมูล {analysis['dataset']['source']}  จำนวน {len(analysis['rows'])} แถว")
        line(f"SHA-256 {analysis['dataset']['sha256']}", 9)
        with pdf.table(col_widths=(2, 1.2, 1.2, 1, 1.2, 2.4), line_height=7, headings_style=table_heading) as table:
            table.row(("โมเดล", "ประเมินได้", "ข้อมูลเสีย", "ไม่มีผล", "แจ้งเตือน", "จุดตัด"))
            for run in analysis["runs"]:
                predictions = [row["models"][run["family"]] for row in analysis["rows"]]
                assessed = [cell for cell in predictions if cell is not None]
                table.row((run["family"], str(len(assessed)), "0", str(len(predictions) - len(assessed)),
                           str(sum(cell["is_alert"] for cell in assessed)), repr(run["snapshot"]["threshold"])))
        for run in analysis["runs"]:
            line(f"{run['family']}  {run['snapshot']['id']}  {run['snapshot']['model_sha256']}", 9)
        if analysis["reviews"]:
            line("ผลทบทวนคำเตือน")
            with pdf.table(col_widths=(1, 2, 2), line_height=7, headings_style=table_heading) as table:
                table.row(("แถว", "สถานะ", "ผลทบทวน"))
                review_states = {"open":"รอรับเรื่อง", "acknowledged":"รับเรื่องแล้ว",
                                 "in_progress":"กำลังตรวจสอบ", "closed":"ปิดแล้ว"}
                dispositions = {"confirmed_attack":"ยืนยันการโจมตี", "false_positive":"คำเตือนคลาดเคลื่อน",
                                "uncertain":"ยังสรุปไม่ได้"}
                for review in analysis["reviews"]:
                    table.row((str(review["row_index"]), review_states[review["state"]],
                               dispositions.get(review["disposition"], "ยังไม่สรุป")))
    line("คำเตือนหรือไม่มีคำเตือนเป็นผลจากโมเดล แถวที่ประเมินไม่ได้ต้องตรวจเพิ่มเติม การปิดเคสเป็นสถานะงาน")
    return bytes(pdf.output())
