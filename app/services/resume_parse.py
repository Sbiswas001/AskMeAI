from pypdf import PdfReader

def extract_resume(resume):
    resume_text = ""
    reader = PdfReader(resume)
    for page in reader.pages:
        page_text = page.extract_text()

        if page_text:
            resume_text += page_text + "\n"
    return resume_text
