"""
Test script for the Invoice Extractor Agent.

This script demonstrates how to use the extractor and validates
that Phase 1 is working correctly.

Usage:
    python tests/test_extractor.py
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from agents.extractor import extract_invoice
from utils.image_processor import ImageProcessor
import json


def test_extractor_with_sample():
    """
    Test the extractor with a sample invoice image.
    
    You should place a sample invoice image in the tests/sample_invoices/ directory.
    """
    
    print("=" * 70)
    print("INVOICE EXTRACTOR - PHASE 1 TEST")
    print("=" * 70)
    print()
    
    # Check for sample invoices
    sample_dir = project_root / "tests" / "sample_invoices"
    
    if not sample_dir.exists():
        print(f"❌ Sample directory not found: {sample_dir}")
        print()
        print("Please create the directory and add a sample invoice image:")
        print(f"   mkdir {sample_dir}")
        print(f"   # Then add an invoice image (JPG, PNG, or PDF) to that directory")
        return
    
    # Find first image or PDF in sample directory
    sample_files = []
    for pattern in ['*.jpg', '*.jpeg', '*.png', '*.pdf']:
        sample_files.extend(list(sample_dir.glob(pattern)))
    
    if not sample_files:
        print(f"❌ No invoice files found in: {sample_dir}")
        print()
        print("Please add a sample invoice (JPG, PNG, or PDF) to test the extractor.")
        print()
        print("You can:")
        print("  1. Download a sample invoice image from the internet")
        print("  2. Create a simple test invoice using any tool")
        print("  3. Use any existing invoice image you have")
        return
    
    # Use the first found file
    test_file = sample_files[0]
    print(f"📄 Testing with file: {test_file.name}")
    print(f"   File path: {test_file}")
    print()
    
    # Prepare the image (convert PDF if needed, optimize)
    try:
        print("🔄 Preparing image...")
        prepared_image = ImageProcessor.prepare_invoice_image(
            str(test_file),
            output_dir=str(sample_dir / "processed")
        )
        print(f"✅ Image prepared: {prepared_image}")
        print()
    except Exception as e:
        print(f"❌ Image preparation failed: {e}")
        return
    
    # Extract invoice data
    try:
        print("🤖 Calling Groq Vision API (Llama 3.2) to extract invoice data...")
        print("   (This should be very fast - 1-3 seconds with Groq)")
        print()
        
        result = extract_invoice(prepared_image)
        
        if result.success:
            print("✅ EXTRACTION SUCCESSFUL!")
            print()
            print("=" * 70)
            print("EXTRACTED DATA:")
            print("=" * 70)
            
            # Display extracted data in a readable format
            data = result.data
            
            print(f"\n📋 Vendor: {data.vendor_name or 'N/A'}")
            print(f"🔢 Invoice Number: {data.invoice_number or 'N/A'}")
            print(f"📅 Invoice Date: {data.invoice_date or 'N/A'}")
            print(f"📅 Due Date: {data.due_date or 'N/A'}")
            print(f"💰 Currency: {data.currency or 'N/A'}")
            print()
            print(f"💵 Subtotal: {data.subtotal or 'N/A'}")
            print(f"💵 Tax: {data.tax_amount or 'N/A'}")
            print(f"💵 Total: {data.total_amount or 'N/A'}")
            print()
            
            if data.line_items:
                print(f"📦 Line Items ({len(data.line_items)}):")
                for i, item in enumerate(data.line_items, 1):
                    print(f"   {i}. {item.description or 'N/A'}")
                    print(f"      Qty: {item.quantity or 'N/A'}, "
                          f"Unit Price: {item.unit_price or 'N/A'}, "
                          f"Amount: {item.amount or 'N/A'}")
            else:
                print("📦 Line Items: None extracted")
            
            print()
            print("=" * 70)
            print("FULL JSON OUTPUT:")
            print("=" * 70)
            print(json.dumps(data.model_dump(), indent=2, default=str))
            print()
            
            # Validation check
            print("=" * 70)
            print("BASIC VALIDATION:")
            print("=" * 70)
            
            checks = []
            checks.append(("Vendor name extracted", data.vendor_name is not None))
            checks.append(("Invoice number extracted", data.invoice_number is not None))
            checks.append(("Total amount extracted", data.total_amount is not None))
            checks.append(("Currency identified", data.currency is not None))
            
            if data.subtotal and data.tax_amount and data.total_amount:
                expected_total = float(data.subtotal) + float(data.tax_amount)
                actual_total = float(data.total_amount)
                math_correct = abs(expected_total - actual_total) < 0.02
                checks.append(("Math check (subtotal + tax = total)", math_correct))
            
            for check_name, passed in checks:
                status = "✅" if passed else "⚠️"
                print(f"{status} {check_name}")
            
            print()
            
        else:
            print("❌ EXTRACTION FAILED")
            print()
            print(f"Error: {result.error_message}")
            if result.raw_response:
                print()
                print("Raw response:")
                print(result.raw_response[:500])
        
    except Exception as e:
        print(f"❌ Extraction error: {e}")
        import traceback
        traceback.print_exc()


def test_invoice_models():
    """Test that the Pydantic models work correctly."""
    
    print("\n" + "=" * 70)
    print("TESTING PYDANTIC MODELS")
    print("=" * 70)
    print()
    
    from models.invoice import InvoiceData, LineItem
    from decimal import Decimal
    from datetime import date
    
    try:
        # Create sample data
        line_item = LineItem(
            description="Test Service",
            quantity=10.0,
            unit_price=Decimal("50.00"),
            amount=Decimal("500.00")
        )
        
        invoice = InvoiceData(
            vendor_name="Test Vendor",
            invoice_number="TEST-001",
            invoice_date=date(2026, 4, 13),
            due_date=date(2026, 5, 13),
            subtotal=Decimal("500.00"),
            tax_amount=Decimal("50.00"),
            total_amount=Decimal("550.00"),
            currency="USD",
            line_items=[line_item]
        )
        
        print("✅ LineItem model works correctly")
        print("✅ InvoiceData model works correctly")
        print()
        print("Sample invoice:")
        print(json.dumps(invoice.model_dump(), indent=2, default=str))
        print()
        
    except Exception as e:
        print(f"❌ Model test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Test models first
    test_invoice_models()
    
    # Test extractor with sample invoice
    test_extractor_with_sample()
    
    print()
    print("=" * 70)
    print("PHASE 1 TESTING COMPLETE")
    print("=" * 70)
    print()
    print("If extraction succeeded, Phase 1 is working correctly! 🎉")
    print()
    print("Next steps:")
    print("  1. Test with different invoice formats to verify robustness")
    print("  2. When ready, say 'next phase' to move to Phase 2")
    print()
