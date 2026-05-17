"""
============================================================
보고서 자동화 메인 스크립트
============================================================
입력:
  - data_sales.xlsx      (엑셀 데이터)
  - notes_memo.docx      (수기 메모, [태그] 형식)
  - template_report.docx (보고서 템플릿)

처리:
  1) 엑셀 → 표로 변환
  2) 메모에서 [배경]/[이슈]/[제언] 자동 분리
  3) 데이터 보고 한줄 코멘트 자동 생성 (간단한 규칙 기반)
  4) 템플릿의 {{변수}} 자리에 모두 배치

출력:
  - 최종보고서.docx
============================================================
"""
import pandas as pd
import re
from datetime import date
from docx import Document
from docxtpl import DocxTemplate
from docx.shared import Pt

# ─────────────────────────────────────────────────────────
# 1. 엑셀 데이터 읽기
# ─────────────────────────────────────────────────────────
df = pd.read_excel("/home/claude/data_sales.xlsx")
print("[1] 엑셀 데이터:")
print(df.to_string(index=False))

# 표를 docxtpl이 이해할 수 있는 형태로 변환
headers = list(df.columns)
rows = df.values.tolist()

# ─────────────────────────────────────────────────────────
# 2. 수기 메모(.docx)에서 [태그] 기반으로 섹션 분리
# ─────────────────────────────────────────────────────────
memo_doc = Document("/home/claude/notes_memo.docx")
memo_text = "\n".join(p.text for p in memo_doc.paragraphs if p.text.strip())

# 정규식으로 [태그] 단위로 자동 분리
sections = {}
pattern = re.compile(r"\[([^\]]+)\]\s*(.+)")
for line in memo_text.split("\n"):
    m = pattern.match(line.strip())
    if m:
        tag, content = m.group(1), m.group(2)
        sections[tag] = content

print("\n[2] 메모에서 추출한 섹션:")
for k, v in sections.items():
    print(f"  [{k}] -> {v[:40]}...")

# ─────────────────────────────────────────────────────────
# 3. 데이터 보고 한줄 코멘트 자동 생성 (규칙 기반)
#    실무에서는 이 부분을 Claude/Gemma API 호출로 대체하면 됨
# ─────────────────────────────────────────────────────────
total_target = df["목표"].sum()
total_actual = df["실적"].sum()
overall_rate = round(total_actual / total_target * 100, 1)

best_team = df.loc[df["달성률(%)"].idxmax(), "부서"]
worst_team = df.loc[df["달성률(%)"].idxmin(), "부서"]

ai_summary = (
    f"전사 목표 대비 달성률은 {overall_rate}% 수준이며, "
    f"{best_team}이(가) 가장 높은 성과를, {worst_team}이(가) 가장 낮은 성과를 기록했습니다."
)
print(f"\n[3] AI 자동 코멘트:\n  {ai_summary}")

# ─────────────────────────────────────────────────────────
# 4. 템플릿에 모두 배치
#    docxtpl은 {{변수}}를 그대로 치환해주는 라이브러리
# ─────────────────────────────────────────────────────────
# docxtpl은 표를 코드로 그릴 수 있지만, 단순화를 위해 여기서는
# 텍스트 자리표시자만 채우고, 표는 python-docx로 직접 삽입합니다.
tpl = DocxTemplate("/home/claude/template_report.docx")

context = {
    "report_date": date.today().strftime("%Y-%m-%d"),
    "author": "홍길동",
    "background": sections.get("배경", "(메모에 [배경] 항목 없음)"),
    "issue":      sections.get("이슈", "(메모에 [이슈] 항목 없음)"),
    "suggestion": sections.get("제언", "(메모에 [제언] 항목 없음)"),
    "ai_summary": ai_summary,
    "sales_table": "[TABLE_PLACEHOLDER]",  # 표는 다음 단계에서 직접 삽입
}
tpl.render(context)
tpl.save("/home/claude/임시_보고서.docx")

# ─────────────────────────────────────────────────────────
# 5. 표 자리표시자를 진짜 표로 교체
# ─────────────────────────────────────────────────────────
final = Document("/home/claude/임시_보고서.docx")
for i, para in enumerate(final.paragraphs):
    if "[TABLE_PLACEHOLDER]" in para.text:
        # 자리표시자 문단의 내용을 비우고
        para.text = ""
        # 그 자리에 표를 새로 만들어 삽입
        table = final.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = "Light Grid Accent 1"
        # 헤더 행
        for j, h in enumerate(headers):
            cell = table.rows[0].cells[j]
            cell.text = str(h)
            for run in cell.paragraphs[0].runs:
                run.bold = True
        # 데이터 행
        for r_idx, row in enumerate(rows, start=1):
            for c_idx, val in enumerate(row):
                table.rows[r_idx].cells[c_idx].text = str(val)

        # 표를 자리표시자 문단의 바로 뒤로 이동
        para._element.addnext(table._element)
        break

# ─────────────────────────────────────────────────────────
# 6. 최종 저장
# ─────────────────────────────────────────────────────────
output_path = "/mnt/user-data/outputs/최종보고서.docx"
final.save(output_path)
print(f"\n✅ 최종 보고서 생성 완료: {output_path}")
