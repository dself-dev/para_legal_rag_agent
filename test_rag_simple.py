"""
build_legal_rag_index.py
========================

One-time (or update) script to:
- Load all PDF files from the 'pdf_sources/' folder
- Split documents into overlapping chunks
- Generate embeddings using Ollama
- Build and save a persistent FAISS vector store for fast retrieval

This index is used by the main paralegal agent (via tools.py).

Prerequisites:
- Ollama running with the same model as LLM_MODEL below
- PDFs placed in pdf_sources/ (e.g. US_Constitution.pdf, Brandenburg_v_Ohio.pdf)

Run this script whenever you add or change PDFs.

Usage:
    python build_legal_rag_index.py
"""

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import PromptTemplate
from langchain_ollama import ChatOllama
import os

# ── Configuration ──────────────────────────────────────────────────────────
PDF_FOLDER = "pdf_sources"
FULL_PATH = os.path.join(os.getcwd(), PDF_FOLDER)

# Must match the model used in tools.py for consistent embeddings
LLM_MODEL = "qwen2.5:14b"

INDEX_DIR = "faiss_index_legal_docs"  # Where the FAISS index is saved

# ── Load and split PDFs ────────────────────────────────────────────────────
print(f"Scanning for PDFs in: {FULL_PATH}")
loader = DirectoryLoader(
    FULL_PATH,
    glob="*.pdf",
    loader_cls=PyPDFLoader
)
docs = loader.load()

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,          # ~200–300 words per chunk
    chunk_overlap=200,        # Overlap for better context continuity
    length_function=len,
)
chunks = text_splitter.split_documents(docs)

print(f"Loaded {len(docs)} pages → split into {len(chunks)} chunks")

# ── Build embeddings and FAISS index ───────────────────────────────────────
print(f"Generating embeddings with {LLM_MODEL}...")
print("This may take 1–5 minutes the first time. Please wait...")
print("(Do NOT interrupt unless stuck for >10 minutes)")

embeddings = OllamaEmbeddings(model=LLM_MODEL)
vectorstore = FAISS.from_documents(chunks, embeddings)

# Save to disk (fast reloads in the agent)
vectorstore.save_local(INDEX_DIR)
print(f"FAISS index successfully created and saved to: {INDEX_DIR}")

# ── Optional: Quick RAG test after building ────────────────────────────────
llm = ChatOllama(model=LLM_MODEL, temperature=0.1)

rag_prompt = PromptTemplate.from_template("""
You are a precise legal research assistant. Use ONLY the provided context.
If the answer is not in the context, clearly say so. Do NOT invent facts.

Context:
{context}

Question: {question}

Concise answer with source citation:
""")

def test_retrieval(question: str):
    """Quick test function to verify the newly built index."""
    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
    relevant_docs = retriever.invoke(question)

    if not relevant_docs:
        print("=" * 80)
        print("Question:", question)
        print("Answer: No relevant information found in the documents.")
        print("=" * 80)
        return

    context = "\n\n".join(
        f"From {os.path.basename(doc.metadata['source'])} (page ~{doc.metadata.get('page', '?')}):\n{doc.page_content}"
        for doc in relevant_docs
    )

    response = llm.invoke(rag_prompt.format(context=context, question=question))

    print("=" * 80)
    print("Question:", question)
    print("\nAnswer:")
    print(response.content.strip())
    print("\nSources used:")
    for doc in relevant_docs:
        source = os.path.basename(doc.metadata["source"])
        page = doc.metadata.get("page", "?")
        print(f"  - {source} (page ~{page})")
    print("=" * 80 + "\n")

# ── Main execution ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\nIndex build complete! You can now run 'python main.py' to use the agent.")
    print("Want to run a quick test query against the new index? (y/n)")

    choice = input().strip().lower()
    if choice == 'y':
        print("\nTest mode active. Ask legal questions or type 'quit'/'exit'/'q' to stop.\n")
        while True:
            query = input("Your test question: ").strip()
            if query.lower() in ['quit', 'exit', 'q']:
                print("Test mode ended. Goodbye!")
                break
            if query:
                test_retrieval(query)
    else:
        print("No test needed. Run 'python main.py' to start the paralegal agent.")