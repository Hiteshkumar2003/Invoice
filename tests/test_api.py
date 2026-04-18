"""
Test script for Phase 4: FastAPI Web Interface

This script tests all API endpoints using the requests library.
It demonstrates how to interact with the API programmatically.

Run the API first with: uvicorn main:app --reload
Then run this script: python tests/test_api.py
"""

import requests
import json
from pathlib import Path
import time

# API base URL
BASE_URL = "http://localhost:8000"

def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def test_health_check():
    """Test the health check endpoint."""
    print_section("1. Health Check")
    
    response = requests.get(f"{BASE_URL}/")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✓ Health check passed!")


def test_upload_invoice(file_path: str, store: bool = True):
    """Test uploading and processing an invoice."""
    print_section(f"2. Upload Invoice: {Path(file_path).name}")
    
    with open(file_path, 'rb') as f:
        files = {'file': (Path(file_path).name, f, 'application/octet-stream')}
        params = {'store': store}
        response = requests.post(f"{BASE_URL}/upload", files=files, params=params)
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✓ Upload successful!")
        print(f"  Invoice ID: {data['invoice_id']}")
        print(f"  Stored: {data['stored']}")
        print(f"  Message: {data['message']}")
        
        # Print extraction results
        if data['extraction']['success']:
            invoice_data = data['extraction']['invoice_data']
            print(f"\n  Extracted Data:")
            print(f"    Vendor: {invoice_data['vendor_name']}")
            print(f"    Invoice #: {invoice_data['invoice_number']}")
            print(f"    Date: {invoice_data['invoice_date']}")
            print(f"    Total: ${invoice_data['total_amount']} {invoice_data['currency']}")
            print(f"    Line Items: {len(invoice_data['line_items'])}")
        
        # Print validation results
        if data['extraction'].get('validation'):
            validation = data['extraction']['validation']
            print(f"\n  Validation:")
            print(f"    Valid: {validation['is_valid']}")
            print(f"    Confidence: {validation['confidence_score']:.2%}")
            print(f"    Summary: {validation['summary']}")
            
            if validation['issues']:
                print(f"    Issues ({len(validation['issues'])}):")
                for issue in validation['issues'][:3]:  # Show first 3 issues
                    print(f"      - [{issue['severity']}] {issue['field']}: {issue['message']}")
        
        return data['invoice_id']
    else:
        print(f"✗ Upload failed: {response.text}")
        return None


def test_search(query: str, n_results: int = 3):
    """Test semantic search."""
    print_section(f"3. Semantic Search: '{query}'")
    
    payload = {
        "query": query,
        "n_results": n_results
    }
    
    response = requests.post(f"{BASE_URL}/search", json=payload)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✓ Found {data['count']} results:")
        
        for i, result in enumerate(data['results'], 1):
            print(f"\n  Result {i}:")
            print(f"    Invoice ID: {result['invoice_id']}")
            print(f"    Similarity: {1 - result['distance']:.2%}")
            print(f"    Vendor: {result['metadata'].get('vendor_name', 'N/A')}")
            print(f"    Invoice #: {result['metadata'].get('invoice_number', 'N/A')}")
            print(f"    Total: ${result['metadata'].get('total_amount', 'N/A')}")
    else:
        print(f"✗ Search failed: {response.text}")


def test_ask_question(question: str, n_context: int = 3):
    """Test natural language Q&A."""
    print_section(f"4. Ask Question: '{question}'")
    
    payload = {
        "question": question,
        "n_context": n_context
    }
    
    response = requests.post(f"{BASE_URL}/ask", json=payload)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        if data['success']:
            print(f"\n✓ Answer:")
            print(f"  {data['answer']}")
            
            print(f"\n  Context ({len(data['context_invoices'])} invoices):")
            for i, ctx in enumerate(data['context_invoices'], 1):
                print(f"    {i}. {ctx['metadata'].get('vendor_name', 'N/A')} - "
                      f"Invoice #{ctx['metadata'].get('invoice_number', 'N/A')} "
                      f"(Relevance: {ctx['relevance']:.2%})")
        else:
            print(f"✗ Question failed: {data.get('error_message', 'Unknown error')}")
    else:
        print(f"✗ Question failed: {response.text}")


def test_get_stats():
    """Test database statistics."""
    print_section("5. Database Statistics")
    
    response = requests.get(f"{BASE_URL}/stats")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✓ Database Stats:")
        print(f"  Total Invoices: {data['total_invoices']}")
        print(f"  Collection: {data['collection_name']}")
        print(f"  Database Path: {data['database_path']}")
    else:
        print(f"✗ Stats failed: {response.text}")


def main():
    """Run all API tests."""
    print("\n" + "█" * 80)
    print("  PHASE 4: FastAPI Web Interface - API Test Suite")
    print("█" * 80)
    
    try:
        # Test 1: Health check
        test_health_check()
        time.sleep(0.5)
        
        # Test 2: Upload invoices
        # Note: Update these paths to point to your actual sample invoices
        sample_invoices = [
            "tests/sample_invoices/invoice1.png",
            "tests/sample_invoices/invoice2.png",
            "tests/sample_invoices/invoice3.png"
        ]
        
        uploaded_ids = []
        for invoice_path in sample_invoices:
            if Path(invoice_path).exists():
                invoice_id = test_upload_invoice(invoice_path, store=True)
                if invoice_id:
                    uploaded_ids.append(invoice_id)
                time.sleep(1)  # Give the system time to process
            else:
                print(f"\n⚠️  Sample invoice not found: {invoice_path}")
                print("  Skipping upload test. Add sample invoices to tests/sample_invoices/")
        
        if uploaded_ids:
            # Test 3: Semantic search
            test_search("SuperStore invoices", n_results=3)
            time.sleep(0.5)
            
            test_search("invoices over $500", n_results=3)
            time.sleep(0.5)
            
            # Test 4: Q&A
            test_ask_question("What is the total amount of all invoices?")
            time.sleep(0.5)
            
            test_ask_question("Which vendor has the highest invoice?")
            time.sleep(0.5)
            
            # Test 5: Stats
            test_get_stats()
        else:
            print("\n⚠️  No invoices uploaded. Skipping search and Q&A tests.")
            print("  Add sample invoices to tests/sample_invoices/ and try again.")
        
        # Final summary
        print_section("Test Summary")
        print("✓ All API tests completed!")
        print("\nYou can also test the API interactively:")
        print(f"  • Swagger UI: {BASE_URL}/docs")
        print(f"  • ReDoc: {BASE_URL}/redoc")
        
    except requests.exceptions.ConnectionError:
        print("\n✗ Error: Could not connect to API server!")
        print("  Make sure the API is running: uvicorn main:app --reload")
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
