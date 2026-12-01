# ACCESS-AI Test Plan

| ID | Test | Expected result |
|---|---|---|
| TC-01 | Register student | Account is created |
| TC-02 | Register teacher | Account is created |
| TC-03 | Login with valid credentials | Dashboard opens |
| TC-04 | Login with invalid credentials | Error shown |
| TC-05 | Teacher creates lecture | Lecture appears in teacher dashboard |
| TC-06 | Student opens published lecture | Lecture detail appears |
| TC-07 | Student opens classroom | Live caption interface loads |
| TC-08 | Microphone permission denied | Helpful browser error/status appears |
| TC-09 | OCR TXT/PDF/DOCX | Text is extracted |
| TC-10 | OCR image with Tesseract | Text is extracted if engine/language pack installed |
| TC-11 | Text-to-Speech | Browser reads entered/extracted text |
| TC-12 | Lecture summary | Summary generated from saved transcript |
| TC-13 | Keywords/questions | Key terms and revision prompts appear |
| TC-14 | Lecture Q&A | Answer is selected from transcript sentences |
| TC-15 | PDF report | A downloadable PDF is produced |
| TC-16 | Student opens admin page | Access is denied |
