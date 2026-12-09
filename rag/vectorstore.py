import os
import shutil
from langchain_community.vectorstores import FAISS
from agent.llm import get_embeddings
from rag.pdf_processor import load_policy_documents, split_policy_text

POLICY_INDEX_DIR = "faiss_index_local"


def build_policy_index(chunks: list[str], index_dir: str = POLICY_INDEX_DIR):
    embeddings = get_embeddings()
    vectorstore = FAISS.from_texts(texts=chunks, embedding=embeddings)
    vectorstore.save_local(index_dir)
    return vectorstore


def load_policy_index(index_dir: str = POLICY_INDEX_DIR):
    index_file = os.path.join(index_dir, "index.faiss")
    if not os.path.exists(index_file):
        return None
    embeddings = get_embeddings()
    return FAISS.load_local(index_dir, embeddings, allow_dangerous_deserialization=True)


def _is_index_stale(data_dir: str, index_dir: str) -> bool:
    index_file = os.path.join(index_dir, "index.faiss")
    if not os.path.exists(index_file):
        return True

    index_mtime = os.path.getmtime(index_file)
    if not os.path.exists(data_dir):
        return False
    if os.path.getmtime(data_dir) > index_mtime:
        return True

    for filename in os.listdir(data_dir):
        if filename.lower().endswith(".pdf"):
            if os.path.getmtime(os.path.join(data_dir, filename)) > index_mtime:
                return True
    return False


def get_policy_vectorstore(data_dir: str = "data", index_dir: str = POLICY_INDEX_DIR):
    if not _is_index_stale(data_dir=data_dir, index_dir=index_dir):
        cached = load_policy_index(index_dir=index_dir)
        if cached:
            return cached

    if os.path.exists(index_dir):
        shutil.rmtree(index_dir)

    raw_text = load_policy_documents(data_dir=data_dir)
    chunks = split_policy_text(raw_text)
    if not chunks:
        return None

    return build_policy_index(chunks=chunks, index_dir=index_dir)
