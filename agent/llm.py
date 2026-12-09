import os
from openai import OpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings


def get_embeddings():
    provider = os.getenv("EMBEDDING_PROVIDER") or os.getenv("LLM_PROVIDER", "openai")
    model = os.getenv("EMBEDDING_MODEL")

    if provider == "openai":
        return OpenAIEmbeddings(model=model or "text-embedding-3-small")
    if provider == "ollama":
        return OllamaEmbeddings(model=model or "embeddinggemma:latest")
    if provider == "google":
        return GoogleGenerativeAIEmbeddings(model=model or "models/gemini-embedding-001")

    raise ValueError(f"EMBEDDING_PROVIDER não suportado: {provider!r}")


def build_llm(tools: list):
    provider = os.getenv("LLM_PROVIDER", "openai")
    model = os.getenv("LLM_MODEL", "gpt-5.4-mini")

    if provider == "openai":
        llm = ChatOpenAI(model=model, temperature=0.2)
    elif provider == "google":
        llm = ChatGoogleGenerativeAI(model=model, temperature=0.2)
    elif provider == "ollama":
        llm = ChatOllama(model=model, temperature=0.2)
    elif provider == "anthropic":
        llm = ChatAnthropic(model=model, temperature=0.2)
    else:
        raise ValueError(f"LLM_PROVIDER não suportado: {provider!r}")

    return llm.bind_tools(tools), model


def transcribe_audio(audio_file) -> str:
    client = OpenAI()
    model = os.getenv("OPENAI_STT_MODEL", "gpt-4o-mini-transcribe")
    transcription = client.audio.transcriptions.create(
        model=model,
        file=audio_file,
        language="pt",
    )
    return transcription.text.strip()
