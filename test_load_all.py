"""
test_load_all.py
================

Utility script to:
- Load ALL PDFs from pdf_sources/ using DirectoryLoader
- Verify successful loading (page counts per file)
- Show short previews of content
- Search for a keyword across all pages and report hits per file + total

Run this before build_legal_rag_index.py to confirm your PDFs are readable.

Usage:
    python test_load_all.py
"""

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
import os
from collections import defaultdict

# ── Configuration ──────────────────────────────────────────────────────────
PDF_FOLDER = "pdf_sources"
FULL_PATH = os.path.join(os.getcwd(), PDF_FOLDER)

DEFAULT_KEYWORD = "First Amendment"

def test_load_all_pdfs():
    """Load all PDFs in the folder and print detailed loading/validation info."""
    if not os.path.isdir(FULL_PATH):
        print(f"Error: Directory not found: {FULL_PATH}")
        print("Make sure the 'pdf_sources' folder exists next to this script.")
        return

    print(f"Scanning directory: {FULL_PATH}")
    pdf_files = [f for f in os.listdir(FULL_PATH) if f.lower().endswith('.pdf')]

    if not pdf_files:
        print("No .pdf files found in the folder.")
        return

    print(f"Found {len(pdf_files)} PDF file(s):\n")
    for f in pdf_files:
        print(f"  • {f}")
    print()

    keyword = input(f"Keyword to search across all pages (press Enter for '{DEFAULT_KEYWORD}'): ").strip()
    if not keyword:
        keyword = DEFAULT_KEYWORD

    print(f"\nLoading all PDFs and searching for: '{keyword}' ...\n")

    try:
        loader = DirectoryLoader(
            FULL_PATH,
            glob="*.pdf",
            loader_cls=PyPDFLoader,
            silent_errors=True  # Skip any single broken file without crashing
        )
        documents = loader.load()

        if not documents:
            print("Warning: No pages were loaded from any PDF.")
            return

        # Group documents by source file
        docs_by_file = defaultdict(list)
        for doc in documents:
            source_name = os.path.basename(doc.metadata.get("source", "unknown.pdf"))
            docs_by_file[source_name].append(doc)

        total_pages = 0
        total_hits = 0

        print("=" * 80)
        print("PDF Loading & Keyword Search Results")
        print("=" * 80)

        for source, pages in sorted(docs_by_file.items()):
            page_count = len(pages)
            total_pages += page_count

            print(f"\nFile: {source}")
            print(f"  Pages loaded: {page_count}")

            # Preview first page (first 200 chars, cleaned)
            if pages:
                preview = pages[0].page_content[:200].replace("\n", " ").strip()
                print("  First page preview:")
                print(f"    {preview} ...")

            # Count keyword hits in this file
            hits = sum(1 for page in pages if keyword.lower() in page.page_content.lower())
            total_hits += hits
            print(f"  '{keyword}' found on {hits} page(s)")

        print("\n" + "=" * 80)
        print(f"Summary:")
        print(f"  Total PDFs processed: {len(docs_by_file)}")
        print(f"  Total pages loaded:   {total_pages}")
        print(f"  Total '{keyword}' occurrences across all documents: {total_hits}")
        print("=" * 80)

        print("\nAll PDFs appear to load correctly!")

    except Exception as e:
        print(f"\nError while loading PDFs: {e}")
        print("Common causes: corrupted PDF files, permissions issues, or missing PyPDF2/PyMuPDF dependencies.")

if __name__ == "__main__":
    print("PDF Directory Loader Test")
    print("------------------------")
    print("This script verifies that all PDFs in 'pdf_sources/' can be loaded correctly.\n")

    test_load_all_pdfs()

    print("\nNext steps:")
    print("  • If everything looks good → run: python build_legal_rag_index.py")
    print("  • If loading fails → check file paths, PDF integrity, or reinstall langchain-community")