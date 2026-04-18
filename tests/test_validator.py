"""
Test script for Phase 2: Invoice Validation Agent.

This script tests the validation agent by running extraction (Phase 1)
and then validating the results (Phase 2).

Usage:
    python tests/test_validator.py
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from agents.extractor import extract_invoice
from agents.validator import validate_invoice
from utils.image_processor import ImageProcessor
import json


def test_phase_2():
    """
    Test Phase 2: Validation Agent
    """
    
    print("=" * 70)
    print("PHASE 2 TEST: INVOICE VALIDATION AGENT")
    print("=" * 70)
    print()
    
    # Check for sample invoices
    sample_dir = project_root / "tests" / "sample_invoices"
    
    if not sample_dir.exists():
        print(f"❌ Sample directory not found: {sample_dir}")
        return
    
    # Find first invoice file
    sample_files = []
    for pattern in ['*.jpg', '*.jpeg', '*.png', '*.pdf']:
        sample_files.extend(list(sample_dir.glob(pattern)))
    
    if not sample_files:
        print(f"❌ No invoice files found in: {sample_dir}")
        return
    
    test_file = sample_files[0]
    print(f"📄 Testing with file: {test_file.name}")
    print()
    
    # PHASE 1: Extract invoice data
    print("=" * 70)
    print("PHASE 1: EXTRACTION")
    print("=" * 70)
    
    try:
        # Prepare image
        prepared_image = ImageProcessor.prepare_invoice_image(
            str(test_file),
            output_dir=str(sample_dir / "processed")
        )
        
        # Extract data
        print("🔄 Extracting invoice data...")
        extraction_result = extract_invoice(prepared_image)
        
        if not extraction_result.success:
            print(f"❌ Extraction failed: {extraction_result.error_message}")
            return
        
        print("✅ Extraction successful!")
        print()
        print("Extracted Data:")
        print(f"  Vendor: {extraction_result.data.vendor_name}")
        print(f"  Invoice #: {extraction_result.data.invoice_number}")
        print(f"  Total: {extraction_result.data.total_amount} {extraction_result.data.currency}")
        print()
        
    except Exception as e:
        print(f"❌ Extraction error: {e}")
        return
    
    # PHASE 2: Validate extracted data
    print("=" * 70)
    print("PHASE 2: VALIDATION")
    print("=" * 70)
    
    try:
        print("🔍 Validating extracted data...")
        print()
        
        validation_result = validate_invoice(extraction_result.data)
        
        # Display validation summary
        print("=" * 70)
        print("VALIDATION SUMMARY")
        print("=" * 70)
        print(f"\n{validation_result.summary}\n")
        print(f"Confidence Score: {validation_result.confidence_score:.1%}")
        print(f"Overall Status: {'✅ VALID' if validation_result.is_valid else '❌ INVALID'}")
        print()
        print(f"Issues Found:")
        print(f"  ❌ Errors: {validation_result.error_count}")
        print(f"  ⚠️  Warnings: {validation_result.warning_count}")
        print(f"  ℹ️  Info: {validation_result.info_count}")
        print()
        
        # Display individual issues
        if validation_result.issues:
            print("=" * 70)
            print("DETAILED VALIDATION ISSUES")
            print("=" * 70)
            print()
            
            for i, issue in enumerate(validation_result.issues, 1):
                # Icon based on severity
                icon = {
                    'error': '❌',
                    'warning': '⚠️ ',
                    'info': 'ℹ️ '
                }.get(issue.severity, '•')
                
                print(f"{i}. {icon} [{issue.severity.upper()}] {issue.field}")
                print(f"   Message: {issue.message}")
                if issue.current_value is not None:
                    print(f"   Current Value: {issue.current_value}")
                if issue.expected_value is not None:
                    print(f"   Expected Value: {issue.expected_value}")
                print()
        else:
            print("=" * 70)
            print("🎉 NO VALIDATION ISSUES FOUND!")
            print("=" * 70)
            print()
        
        # Display full validated invoice data
        print("=" * 70)
        print("VALIDATED INVOICE DATA")
        print("=" * 70)
        print()
        print(json.dumps(extraction_result.data.dict(), indent=2, default=str))
        print()
        
        # Final recommendation
        print("=" * 70)
        print("RECOMMENDATION")
        print("=" * 70)
        print()
        
        if validation_result.is_valid and validation_result.confidence_score >= 0.9:
            print("This invoice can be automatically processed and stored in the database.")
        elif validation_result.is_valid and validation_result.confidence_score >= 0.7:
            print("This invoice can be processed, but manual review is recommended.")
        elif validation_result.is_valid:
            print("This invoice passed validation but has low confidence. Manual review required.")
        else:
            print("❌ This invoice cannot be automatically processed. Manual correction required.")
        
        print()
        
    except Exception as e:
        print(f"❌ Validation error: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Success message
    print("=" * 70)
    print("PHASE 2 TESTING COMPLETE")
    print("=" * 70)
    print()
    print("✅ Phase 1 (Extraction) + Phase 2 (Validation) are working!")
    print()
    print("Next steps:")
    print("  1. Test with more invoice formats to verify robustness")
    print("  2. When ready, move to Phase 3 (RAG with ChromaDB)")
    print()


if __name__ == "__main__":
    test_phase_2()
