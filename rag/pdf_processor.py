import os
try:
    from pypdf import PdfReader
except ImportError:
    from PyPDF2 import PdfReader
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter


def extract_pdf_text(file_path: str) -> str:
    if not os.path.exists(file_path):
        return ""

    pages_text = []
    with open(file_path, "rb") as pdf_file:
        reader = PdfReader(pdf_file)
        for page in reader.pages:
            content = page.extract_text()
            if content:
                pages_text.append(content)
    return "\n".join(pages_text)


def load_policy_documents(data_dir: str = "data") -> str:
    if not os.path.exists(data_dir):
        return ""

    documents = []
    for filename in sorted(os.listdir(data_dir)):
        if filename.lower().endswith(".pdf"):
            extracted = extract_pdf_text(os.path.join(data_dir, filename))
            if extracted:
                documents.append(extracted)
    return "\n".join(documents)


def split_policy_text(raw_text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", " ", ""],
    )
    return splitter.split_text(raw_text)
