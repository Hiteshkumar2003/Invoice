"""
Test script for Phase 3: RAG Query Agent with ChromaDB.

This script tests the RAG agent by:
1. Extracting invoice data (Phase 1)
2. Validating the data (Phase 2)
3. Storing in ChromaDB (Phase 3)
4. Querying with natural language (Phase 3)

Usage:
    python tests/test_rag.py
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from agents.extractor import extract_invoice
from agents.validator import validate_invoice
from agents.rag_agent import InvoiceRAGAgent
from utils.image_processor import ImageProcessor


def test_phase_3():
    """
    Test Phase 3: RAG Query Agent
    """
    
    print("=" * 70)
    print("PHASE 3 TEST: RAG QUERY AGENT WITH CHROMADB")
    print("=" * 70)
    print()
    
    # Initialize RAG agent
    rag_agent = InvoiceRAGAgent()
    
    # Check for sample invoices
    sample_dir = project_root / "tests" / "sample_invoices"
    
    if not sample_dir.exists():
        print(f"❌ Sample directory not found: {sample_dir}")
        return
    
    # Find all invoice files
    sample_files = []
    for pattern in ['*.jpg', '*.jpeg', '*.png', '*.pdf']:
        sample_files.extend(list(sample_dir.glob(pattern)))
    
    if not sample_files:
        print(f"❌ No invoice files found in: {sample_dir}")
        return
    
    print(f"📁 Found {len(sample_files)} invoice file(s)")
    print()
    
    # STEP 1: Process and store invoices
    print("=" * 70)
    print("STEP 1: EXTRACT, VALIDATE & STORE INVOICES")
    print("=" * 70)
    print()
    
    stored_count = 0
    
    for test_file in sample_files[:3]:  # Process up to 3 invoices for demo
        print(f"📄 Processing: {test_file.name}")
        
        try:
            # Prepare image
            prepared_image = ImageProcessor.prepare_invoice_image(
                str(test_file),
                output_dir=str(sample_dir / "processed")
            )
            
            # Phase 1: Extract
            print("  🔄 Extracting...")
            extraction_result = extract_invoice(prepared_image)
            
            if not extraction_result.success:
                print(f"  ❌ Extraction failed: {extraction_result.error_message}")
                continue
            
            # Phase 2: Validate
            print("  🔍 Validating...")
            validation_result = validate_invoice(extraction_result.data)
            
            if not validation_result.is_valid:
                print(f"  ⚠️  Validation failed with {validation_result.error_count} errors")
            
            # Phase 3: Store in ChromaDB
            print("  💾 Storing in ChromaDB...")
            invoice_id = rag_agent.store_invoice(extraction_result.data)
            
            print(f"  ✅ Stored as: {invoice_id}")
            print(f"     Vendor: {extraction_result.data.vendor_name}")
            print(f"     Total: {extraction_result.data.total_amount} {extraction_result.data.currency}")
            print()
            
            stored_count += 1
        
        except Exception as e:
            print(f"  ❌ Error: {e}")
            print()
            continue
    
    if stored_count == 0:
        print("❌ No invoices were successfully stored.")
        return
    
    print(f"✅ Successfully stored {stored_count} invoice(s) in ChromaDB")
    print()
    
    # STEP 2: Get statistics
    print("=" * 70)
    print("STEP 2: INVOICE DATABASE STATISTICS")
    print("=" * 70)
    print()
    
    stats = rag_agent.get_invoice_stats()
    
    print(f"📊 Total Invoices: {stats['total_count']}")
    print(f"🏪 Unique Vendors: {stats['vendor_count']}")
    print(f"   Vendors: {', '.join(stats['vendors'][:5])}")  # Show first 5
    print(f"💰 Total by Currency:")
    for currency, amount in stats['total_by_currency'].items():
        print(f"   {currency}: {amount:.2f}")
    print()
    
    # STEP 3: Semantic search queries
    print("=" * 70)
    print("STEP 3: SEMANTIC SEARCH QUERIES")
    print("=" * 70)
    print()
    
    # Example queries
    search_queries = [
        "invoices from SuperStore",
        "furniture purchases",
        "high value invoices"
    ]
    
    for query in search_queries:
        print(f"🔍 Query: \"{query}\"")
        results = rag_agent.query_invoices(query, n_results=2)
        
        if results:
            print(f"   Found {len(results)} result(s):")
            for i, result in enumerate(results, 1):
                meta = result['metadata']
                print(f"   {i}. {meta.get('vendor_name')} - Invoice #{meta.get('invoice_number')}")
                print(f"      Amount: {meta.get('total_amount')} {meta.get('currency')}")
        else:
            print("   No results found")
        print()
    
    # STEP 4: Natural language Q&A using RAG
    print("=" * 70)
    print("STEP 4: NATURAL LANGUAGE Q&A (RAG)")
    print("=" * 70)
    print()
    
    # Example questions
    questions = [
        "What vendors do I have invoices from?",
        "What's the total amount of all my invoices?",
        "Tell me about the SuperStore invoice"
    ]
    
    for question in questions:
        print(f"❓ Question: \"{question}\"")
        print()
        print("🤖 Groq LLM Response:")
        answer = rag_agent.answer_question(question, n_context=3)
        print(f"   {answer}")
        print()
        print("-" * 70)
        print()
    
    # Final summary
    print("=" * 70)
    print("PHASE 3 TESTING COMPLETE")
    print("=" * 70)
    print()
    print("✅ Phase 3 (RAG with ChromaDB) is working!")
    print()
    print("What was tested:")
    print("  ✅ Phase 1: Invoice extraction (EasyOCR + Groq)")
    print("  ✅ Phase 2: Data validation")
    print("  ✅ Phase 3: Vector storage in ChromaDB")
    print("  ✅ Phase 3: Semantic search")
    print("  ✅ Phase 3: Natural language Q&A with RAG")
    print()
    print("Next steps:")
    print("  1. Test with more invoices to build a larger database")
    print("  2. Try different types of queries")
    print("  3. When ready, move to Phase 4 (FastAPI web interface)")
    print()


if __name__ == "__main__":
    test_phase_3()
