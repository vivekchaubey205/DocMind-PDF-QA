import pymupdf

def extract_text_from_pdf(file_path):
    text = ""

    with pymupdf.open(file_path) as pdf:

        total_pages = len(pdf)

        for page_number, page in enumerate(pdf):
            page_text = page.get_text()
            text += page_text + "\n"

    return text, total_pages