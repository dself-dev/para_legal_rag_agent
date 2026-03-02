from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import FAISS

print("Building PA index from ALL PDFs in pa_sources folder...")

# Loads every PDF you drop in pa_sources/
loader = DirectoryLoader(
    "pa_sources",
    glob="**/*.pdf",
    loader_cls=PyPDFLoader
)
docs = loader.load()

splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
chunks = splitter.split_documents(docs)

embeddings = OllamaEmbeddings(model="qwen2.5:14b")
vectorstore = FAISS.from_documents(chunks, embeddings)

vectorstore.save_local("faiss_index_pa_legal")
print(f"PA index built successfully! Loaded {len(docs)} PDF files")