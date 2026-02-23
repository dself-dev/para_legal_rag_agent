"""
test_pdf_loader.py
==================

Quick utility script to:
- Verify that PyPDFLoader can read PDFs in pdf_sources/
- Show basic metadata (file names, page counts)
- Preview content snippets
- Search for a keyword across all loaded pages

Great for debugging PDF loading issues before running build_legal_rag_index.py.

Usage:
    python test_pdf_loader.py
"""

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
import os

# ── Configuration ──────────────────────────────────────────────────────────
PDF_FOLDER = "pdf_sources"
FULL_PATH = os.path.join(os.getcwd(), PDF_FOLDER)

KEYWORD_DEFAULT = "First Amendment"  # Change this if you want a different default

def load_and_test_pdfs():
    """Load all PDFs in the folder and run basic validation checks."""
    if not os.path.exists(FULL_PATH):
        print(f"Error: Folder not found: {FULL_PATH}")
        return

    print(f"Scanning folder: {FULL_PATH}")
    pdf_files = [f for f in os.listdir(FULL_PATH) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        print("No PDF files found in the folder.")
        return

    print(f"Found {len(pdf_files)} PDF files:\n")
    for file in pdf_files:
        print(f"  - {file}")

    print("\nLoading PDFs...\n")
    
    total_pages = 0
    total_keyword_hits = 0
    keyword = input(f"Enter keyword to search across all PDFs (default: '{KEYWORD_DEFAULT}'): ").strip() or KEYWORD_DEFAULT

    try:
        # Load all PDFs using DirectoryLoader
        loader = DirectoryLoader(
            FULL_PATH,
            glob="*.pdf",
            loader_cls=PyPDFLoader,
            silent_errors=True  # Skip broken files without crashing
        )
        documents = loader.load()

        if not documents:
            print("No pages could be loaded from any PDF.")
            return

        # Group documents by source file for better reporting
        from collections import defaultdict
        docs_by_file = defaultdict(list)
        for doc in documents:
            source = os.path.basename(doc.metadata.get("source", "unknown"))
            docs_by_file[source].append(doc)
            total_pages += 1

        print("\n" + "="*80)
        print("PDF Loading Summary")
        print("="*80)
        
        for source, pages in docs_by_file.items():
            page_count = len(pages)
            print(f"\nFile: {source}")
            print(f"  Pages loaded: {page_count}")
            
            # Show first page preview (first 300 chars)
            if pages:
                preview = pages[0].page_content[:300].replace("\n", " ").strip()
                print("  First page preview:")
                print(f"    {preview}...")
            
            # Count keyword occurrences in this file
            hits = sum(1 for page in pages if keyword.lower() in page.page_content.lower())
            total_keyword_hits += hits
            print(f"  '{keyword}' found on {hits} page(s) in this file")

        print("\n" + "="*80)
        print(f"Total pages across all PDFs: {total_pages}")
        print(f"Total '{keyword}' occurrences: {total_keyword_hits}")
        print("="*80)

    except Exception as e:
        print(f"\nError during loading or processing: {e}")
        print("Possible causes: corrupted PDF, missing file, or PyPDF2/PyMuPDF issue.")

if __name__ == "__main__":
    print("PDF Loader Test Tool")
    print("--------------------")
    print("This script checks if your legal PDFs load correctly.\n")
    
    load_and_test_pdfs()
    
    print("\nDone! If everything looks good, run:")
    print("  python build_legal_rag_index.py")
    print("to create the search index for the agent.")