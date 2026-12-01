import importlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class AccessAITestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        os.environ["DATABASE_PATH"] = str(Path(cls._tmp.name) / "test.db")
        os.environ["UPLOAD_FOLDER"] = str(Path(cls._tmp.name) / "uploads")
        import app as access_app

        access_app.app.config["TESTING"] = True
        cls.app_module = access_app
        cls.app = access_app.app

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        self.client = self.app.test_client()

    def _register_and_login(self, name, email, password, role):
        reg_ep = f"/{role}/register"
        login_ep = f"/{role}/login"
        self.client.post(
            reg_ep,
            data={"name": name, "email": email, "password": password},
            follow_redirects=True,
        )
        return self.client.post(
            login_ep,
            data={"email": email, "password": password},
            follow_redirects=False,
        )

    def test_landing_and_portals(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"STUDENT PORTAL", res.data)
        self.assertIn(b"TEACHER PORTAL", res.data)

    def test_tc01_tc02_tc03_tc04_auth_and_portal_isolation(self):
        # TC-01: Register student via Student Portal
        res = self.client.post(
            "/student/register",
            data={"name": "Alice Student", "email": "alice@test.local", "password": "Password123!"},
            follow_redirects=False,
        )
        self.assertEqual(res.status_code, 302)
        self.assertIn("/student/login", res.headers["Location"])

        # TC-02: Register teacher via Teacher Portal
        res = self.client.post(
            "/teacher/register",
            data={"name": "Bob Teacher", "email": "bob@test.local", "password": "Password123!"},
            follow_redirects=False,
        )
        self.assertEqual(res.status_code, 302)
        self.assertIn("/teacher/login", res.headers["Location"])

        # TC-04: Invalid credentials show error
        res = self.client.post(
            "/student/login",
            data={"email": "alice@test.local", "password": "WrongPassword"},
            follow_redirects=True,
        )
        self.assertIn(b"Incorrect email or password.", res.data)

        # Cross-portal isolation: student rejected at teacher login
        res = self.client.post(
            "/teacher/login",
            data={"email": "alice@test.local", "password": "Password123!"},
            follow_redirects=True,
        )
        self.assertIn(b"registered as a Student", res.data)

        # TC-03: Valid student login
        res = self.client.post(
            "/student/login",
            data={"email": "alice@test.local", "password": "Password123!"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Good to see you, Alice Student.", res.data)

        # TC-16: Student denied access to admin and teacher dashboard
        self.assertEqual(self.client.get("/admin/users").status_code, 403)
        self.assertEqual(self.client.get("/teacher/dashboard").status_code, 403)

        # TC-07: Student opens classroom
        self.assertEqual(self.client.get("/classroom").status_code, 200)

    def test_tc05_tc06_tc12_tc13_tc14_tc15_lectures_nlp_and_pdf(self):
        # TC-05: Teacher logs in and creates lecture
        login_res = self._register_and_login("Prof Rao", "rao@test.local", "Password123!", "teacher")
        self.assertEqual(login_res.status_code, 302)
        self.assertIn("/teacher/dashboard", login_res.headers["Location"])

        transcript = (
            "Artificial intelligence enables real-time speech to text captions in classrooms. "
            "Accessible education empowers students with hearing or visual impairments. "
            "Natural language processing summarizes long lectures into concise revision notes."
        )
        res = self.client.post(
            "/api/lectures",
            json={"title": "AI & Accessibility", "language": "en-IN", "transcript": transcript},
        )
        self.assertEqual(res.status_code, 200)
        lid = res.get_json()["lecture_id"]

        # TC-12 & TC-13: Lecture page displays summary, keywords, and revision questions
        detail = self.client.get(f"/lectures/{lid}")
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"AI &amp; Accessibility", detail.data)
        self.assertIn(b"What is the significance of", detail.data)

        # TC-14: Lecture Q&A
        qa = self.client.post(
            "/api/assistant",
            json={"text": transcript, "question": "What does artificial intelligence enable?"},
        )
        self.assertEqual(qa.status_code, 200)
        self.assertIn("captions", qa.get_json()["answer"].lower())

        # TC-15: Downloadable PDF report
        pdf = self.client.get(f"/lectures/{lid}/report")
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.data.startswith(b"%PDF"))

        # TC-06: Student opens published lecture
        self.client.get("/logout")
        self._register_and_login("Sita Student", "sita@test.local", "Password123!", "student")
        self.assertEqual(self.client.get(f"/lectures/{lid}").status_code, 200)

    def test_tc09_tc10_documents_extraction(self):
        self._register_and_login("Doc User", "docuser@test.local", "Password123!", "student")

        # TXT
        res = self.client.post(
            "/documents",
            data={"document": (io.BytesIO(b"Accessible TXT handout content."), "handout.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Accessible TXT handout content.", res.data)

        # DOCX
        from docx import Document

        docx_buf = io.BytesIO()
        doc = Document()
        doc.add_paragraph("Accessible DOCX lecture notes.")
        doc.save(docx_buf)
        docx_buf.seek(0)
        res = self.client.post(
            "/documents",
            data={"document": (docx_buf, "notes.docx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Accessible DOCX lecture notes.", res.data)

        # PDF
        canvas_mod = importlib.import_module("reportlab.pdfgen.canvas")

        pdf_buf = io.BytesIO()
        c = canvas_mod.Canvas(pdf_buf)
        c.drawString(72, 720, "Accessible PDF syllabus text.")
        c.save()
        pdf_buf.seek(0)
        res = self.client.post(
            "/documents",
            data={"document": (pdf_buf, "syllabus.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Accessible PDF syllabus text.", res.data)

        # TC-10: Image upload handles missing Tesseract gracefully instead of 500
        from PIL import Image

        img_buf = io.BytesIO()
        Image.new("RGB", (40, 40), color="white").save(img_buf, format="PNG")
        img_buf.seek(0)
        res = self.client.post(
            "/documents",
            data={"document": (img_buf, "scan.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)

    def test_tc11_tts_and_optional_whisper(self):
        self._register_and_login("Audio User", "audio@test.local", "Password123!", "student")

        # Empty text returns 400
        self.assertEqual(
            self.client.post("/api/tts", json={"text": "", "language": "en-IN", "speed": 1.0}).status_code,
            400,
        )
        # English & Kannada TTS
        en_res = self.client.post(
            "/api/tts", json={"text": "Hello classroom", "language": "en-IN", "speed": 1.0}
        )
        self.assertEqual(en_res.status_code, 200)
        self.assertEqual(en_res.mimetype, "audio/mpeg")
        self.assertGreater(len(en_res.data), 100)

        kn_res = self.client.post(
            "/api/tts", json={"text": "ನಮಸ್ಕಾರ", "language": "kn-IN", "speed": 1.0}
        )
        self.assertEqual(kn_res.status_code, 200)
        self.assertEqual(kn_res.mimetype, "audio/mpeg")
        self.assertGreater(len(kn_res.data), 100)

        # Optional Whisper returns clean 503 when faster-whisper is not installed
        stt_res = self.client.post(
            "/api/transcribe",
            data={"audio": (io.BytesIO(b"RIFF0000"), "sample.wav")},
            content_type="multipart/form-data",
        )
        self.assertEqual(stt_res.status_code, 503)
        self.assertIn(b"faster-whisper", stt_res.data)

    def test_admin_login_and_user_management(self):
        res = self.client.post(
            "/admin/login",
            data={"email": "admin@accessai.local", "password": "ChangeMe123!"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        users_page = self.client.get("/admin/users")
        self.assertEqual(users_page.status_code, 200)
        self.assertIn(b"admin@accessai.local", users_page.data)


if __name__ == "__main__":
    unittest.main()
