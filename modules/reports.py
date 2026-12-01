import os, tempfile
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm

def create_lecture_pdf(lecture):
    path = os.path.join(tempfile.gettempdir(), f"access_ai_{lecture['id']}.pdf")
    styles = getSampleStyleSheet()
    story = [
        Paragraph("ACCESS-AI | Accessible Classroom Assistant", styles["Title"]),
        Spacer(1, 6*mm),
        Paragraph(lecture["title"], styles["Heading1"]),
        Paragraph(f"Language: {lecture['language']} | Created: {lecture['created_at']}", styles["Normal"]),
        Spacer(1, 5*mm),
        Paragraph("AI Summary", styles["Heading2"]),
        Paragraph((lecture["summary"] or "No summary generated.").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"), styles["BodyText"]),
        Spacer(1, 5*mm),
        Paragraph("Lecture Transcript", styles["Heading2"]),
        Paragraph((lecture["transcript"] or "No transcript saved.").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\n","<br/>"), styles["BodyText"])
    ]
    SimpleDocTemplate(path, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm).build(story)
    return path
