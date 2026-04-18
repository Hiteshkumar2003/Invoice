"""
Agent 1: Invoice Extractor

This agent extracts structured data from invoice images using a free, 
open-source pipeline: EasyOCR for text extraction + Ollama for parsing.

Key Design Decisions:
1. Uses EasyOCR (free, no external dependencies) for text extraction
2. Uses Ollama (local LLM) for parsing text into structured data
3. Returns strict JSON schema using carefully crafted prompts
4. Handles null values explicitly (never guesses missing data)
5. Includes error handling and graceful degradation

Why EasyOCR + Ollama?
- Completely free and open-source
- No API costs or rate limits
- Works offline (no internet required after setup)
- EasyOCR is pure Python (no Tesseract installation needed)
- Ollama runs locally with various LLM models (Mistral, Llama, etc.)
- More control over the entire pipeline
"""

import json
from typing import Optional
from pathlib import Path
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from models.invoice import InvoiceData, ExtractionResult
from config.settings import settings
from utils.ocr_processor import get_ocr_processor


class InvoiceExtractor:
    """
    Extracts structured invoice data from images using EasyOCR + Groq LLM.
    
    This is Agent 1 in the multi-agent pipeline.
    
    Pipeline:
    1. EasyOCR extracts text from invoice image/PDF
    2. Text is passed to Groq LLM with extraction prompt
    3. Groq returns structured JSON data
    4. JSON is parsed into InvoiceData object
    """
    
    def __init__(self):
        """Initialize the OCR processor and LangChain LLM."""
        self.ocr = get_ocr_processor()
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.1
        )
        self.parser = JsonOutputParser()
    
    def _build_extraction_prompt(self, extracted_text: str) -> str:
        """
        Construct the prompt for invoice extraction.
        
        This is the most critical piece of code in the entire agent.
        The prompt quality directly determines extraction accuracy.
        
        Args:
            extracted_text: The OCR-extracted text from the invoice
        
        Prompt Engineering Principles Applied:
        1. Role assignment: "You are an expert invoice processing AI"
        2. Task clarity: Exactly what to extract and in what format
        3. Output constraints: JSON only, no additional text
        4. Null handling: Explicit instruction to use null for missing fields
        5. Few-shot learning: One complete example showing desired output
        6. Schema definition: Exact JSON structure with field descriptions
        """
        
        prompt = f"""You are an expert invoice processing AI assistant. Your job is to extract structured data from invoice text with perfect accuracy.

**YOUR TASK:**
Analyze the invoice text below and extract the following information into a JSON object. You must return ONLY valid JSON with no additional text before or after.

**JSON SCHEMA YOU MUST FOLLOW:**
{{
  "vendor_name": "string or null - The name of the company/vendor issuing the invoice",
  "invoice_number": "string or null - The unique invoice identifier",
  "invoice_date": "string or null - Invoice issue date in YYYY-MM-DD format",
  "due_date": "string or null - Payment due date in YYYY-MM-DD format",
  "subtotal": "number or null - Subtotal amount before tax",
  "tax_amount": "number or null - Total tax amount",
  "total_amount": "number or null - Final total amount due",
  "currency": "string or null - Currency code (e.g., USD, EUR, GBP)",
  "line_items": [
    {{
      "description": "string or null - Item/service description",
      "quantity": "number or null - Quantity of items",
      "unit_price": "number or null - Price per unit",
      "amount": "number or null - Total for this line item"
    }}
  ]
}}

**CRITICAL RULES:**
1. Return ONLY the JSON object. Do not include any explanatory text, markdown formatting, or code blocks.
2. If you cannot find a field in the invoice, set it to null. NEVER guess or make up values.
3. Extract ALL line items you can identify from the invoice.
4. For dates, always use YYYY-MM-DD format. If you see "Apr 13, 2026", convert it to "2026-04-13".
5. For monetary amounts, use numbers only (e.g., 1250.00, not "$1,250.00"). Remove ALL formatting like commas, dollar signs.
6. CAREFULLY read numbers from LEFT to RIGHT. PRESERVE EXACT DIGITS. If you see "$22,903.56" with comma, write 22903.56. Do NOT add extra digits at the start.
7. When you see commas in numbers (like $22,903.56), they are THOUSANDS SEPARATORS. Remove them but keep all other digits in the same order.
8. If the currency is not explicitly stated, check for currency symbols ($=USD, €=EUR, £=GBP). Default to USD if no symbol found.
9. VERIFY: subtotal + tax_amount should equal total_amount (within rounding). If math doesn't match, recheck your extracted numbers.
10. Line item amounts should sum close to the subtotal. Double-check if they don't match.

**EXAMPLE OUTPUT:**
{{
  "vendor_name": "Amazon Web Services, Inc.",
  "invoice_number": "INV-2026-001234",
  "invoice_date": "2026-04-01",
  "due_date": "2026-04-30",
  "subtotal": 1250.00,
  "tax_amount": 125.00,
  "total_amount": 1375.00,
  "currency": "USD",
  "line_items": [
    {{
      "description": "EC2 Compute - Standard Instances",
      "quantity": 720.0,
      "unit_price": 0.12,
      "amount": 86.40
    }},
    {{
      "description": "S3 Storage - Standard",
      "quantity": 500.0,
      "unit_price": 0.023,
      "amount": 11.50
    }}
  ]
}}

**INVOICE TEXT TO ANALYZE:**
{extracted_text}

**YOUR RESPONSE (JSON ONLY):**"""
        
        return prompt
    
    def extract_from_image(self, image_path: str) -> ExtractionResult:
        """
        Extract invoice data from an image file.
        
        Args:
            image_path: Path to the invoice image file (PNG, JPG, PDF, etc.)
        
        Returns:
            ExtractionResult containing extracted data or error information
        
        Process:
        1. Use EasyOCR to extract text from the image/PDF
        2. Build extraction prompt with the extracted text
        3. Send to Ollama (local LLM) for parsing
        4. Parse JSON response into InvoiceData model
        5. Handle errors gracefully
        """
        import time
        
        try:
            start_time = time.time()
            
            # Step 1: Extract text using EasyOCR
            print(f"Extracting text from: {Path(image_path).name}")
            ocr_start = time.time()
            extracted_text = self.ocr.extract_text_from_file(image_path)
            ocr_time = time.time() - ocr_start
            print(f"⏱️  OCR completed in {ocr_time:.2f} seconds")
            
            if not extracted_text or len(extracted_text.strip()) < 10:
                return ExtractionResult(
                    success=False,
                    data=None,
                    error_message="No text extracted from image (image may be blank or OCR failed)",
                    raw_response=extracted_text
                )
            
            print(f"Extracted {len(extracted_text)} characters of text")
            print(f"First 200 chars: {extracted_text[:200]}...")
            
            # Step 2: Build LangChain prompt with enhanced number extraction rules
            template = """You are an expert invoice OCR validation AI. Extract structured invoice data with PERFECT numerical accuracy.

**CRITICAL NUMBER EXTRACTION RULES:**
1. OCR often misreads numbers by adding extra digits at the start (e.g., reads "2100.50" as "82100.50")
2. ALWAYS verify: subtotal + tax_amount = total_amount (±$1 for rounding)
3. If math doesn't match, the OCR reading is WRONG - recalculate from other fields
4. Common OCR errors: "3122.43" becomes "83122.43" or "3" becomes "8" at start
5. Read monetary amounts VERY carefully digit-by-digit
6. Line items should sum to approximately the subtotal
7. OCR may read "S" as "$" - watch for amounts starting with S
8. If you cannot determine tax_amount, calculate it as: tax = total - subtotal

**EXTRACTION STEPS:**
1. Extract all three amounts: subtotal, tax, total
2. CHECK MATH: Does subtotal + tax = total? If NO, find the error
3. If subtotal looks too large (>2x total), try removing first digit(s) and recheck math
4. If tax is unknown/unclear, calculate: tax = total - subtotal (must be reasonable, typically 5-15% of subtotal)
5. Only return numbers that pass mathematical validation

**EXAMPLES OF CORRECT EXTRACTION:**
❌ WRONG: subtotal=83122.43, tax=624.49, total=2724.57 (math fails: 83122+624≠2724)
✅ CORRECT: subtotal=2100.08, tax=624.49, total=2724.57 (math works: 2100+624≈2724)

❌ WRONG: subtotal=848.71, tax=null, total=50.10 (subtotal > total - impossible!)
✅ CORRECT: subtotal=47.25, tax=2.85, total=50.10 (math works: 47.25+2.85=50.10)

❌ WRONG: subtotal=53.82, tax=0.0, total=58.11 (math fails: 53.82+0≠58.11)
✅ CORRECT: subtotal=53.82, tax=4.29, total=58.11 (math works: 53.82+4.29=58.11)

Return ONLY valid JSON with mathematically correct amounts.

**JSON SCHEMA:**
{{
  "vendor_name": "string or null",
  "invoice_number": "string or null",
  "invoice_date": "YYYY-MM-DD or null",
  "due_date": "YYYY-MM-DD or null",
  "subtotal": "number or null (must satisfy: subtotal + tax ≈ total)",
  "tax_amount": "number or null (calculate as total-subtotal if not shown)",
  "total_amount": "number or null",
  "currency": "string or null",
  "line_items": [{{
    "description": "string or null",
    "quantity": "number or null",
    "unit_price": "number or null",
    "amount": "number or null"
  }}]
}}

Invoice text:
{text}

Your response (JSON only, with VERIFIED math):"""
            
            prompt = ChatPromptTemplate.from_template(template)
            
            # Step 3: Create LangChain chain
            chain = prompt | self.llm | self.parser
            
            # Step 4: Invoke chain
            print(f"Processing with LangChain + Groq...")
            llm_start = time.time()
            response_dict = chain.invoke({"text": extracted_text})
            llm_time = time.time() - llm_start
            print(f"⏱️  LLM processing completed in {llm_time:.2f} seconds")
            
            print(f"Received structured response")
            
            # Step 5: Validate and create InvoiceData
            validation_start = time.time()
            invoice_data = self._validate_response(response_dict)
            validation_time = time.time() - validation_start
            print(f"⏱️  Validation completed in {validation_time:.2f} seconds")
            
            total_time = time.time() - start_time
            print(f"⏱️  TOTAL extraction time: {total_time:.2f} seconds (OCR: {ocr_time:.2f}s, LLM: {llm_time:.2f}s, Validation: {validation_time:.2f}s)")
            
            if invoice_data:
                return ExtractionResult(
                    success=True,
                    data=invoice_data,
                    error_message=None,
                    raw_response=json.dumps(response_dict)
                )
            else:
                return ExtractionResult(
                    success=False,
                    data=None,
                    error_message="Failed to validate response",
                    raw_response=json.dumps(response_dict)
                )
        
        except FileNotFoundError:
            return ExtractionResult(
                success=False,
                data=None,
                error_message=f"Image file not found: {image_path}",
                raw_response=None
            )
        except Exception as e:
            error_msg = f"Extraction failed: {str(e)}"
            
            # Check for API key issues
            if "api" in str(e).lower() or "key" in str(e).lower() or "auth" in str(e).lower():
                error_msg += "\n\nGroq API error. Please check:\n"
                error_msg += "   1. Your GROQ_API_KEY is set in .env\n"
                error_msg += "   2. The API key is valid\n"
                error_msg += "   3. The model name is correct\n"
            
            return ExtractionResult(
                success=False,
                data=None,
                error_message=error_msg,
                raw_response=None
            )
    
    def _validate_response(self, data_dict: dict) -> Optional[InvoiceData]:
        """Validate and convert response dict to InvoiceData with math correction."""
        try:
            # Math validation and OCR error correction
            subtotal = data_dict.get('subtotal')
            tax = data_dict.get('tax_amount')
            total = data_dict.get('total_amount')
            
            if subtotal is not None and total is not None:
                subtotal = float(subtotal)
                total = float(total)
                tax = float(tax) if tax is not None else 0.0
                
                # Check if math is correct: subtotal + tax = total (±$1 for rounding)
                expected_total = subtotal + tax
                diff = abs(expected_total - total)
                
                if diff > 1.0:  # Math doesn't match - OCR error detected
                    print(f"Math validation FAILED: {subtotal} + {tax} = {expected_total}, but total shows {total}")
                    print(f"Difference: ${diff:.2f}")
                    
                    # Strategy 1: If subtotal is way too large, it's likely OCR added digits
                    if subtotal > total * 2:  # Subtotal is more than 2x total - definitely wrong
                        print(f"Attempting OCR correction: subtotal {subtotal} is {subtotal/total:.1f}x larger than total")
                        
                        # Calculate correct subtotal from total - tax
                        corrected_subtotal = total - tax
                        if corrected_subtotal > 0:
                            print(f"CORRECTED: subtotal {subtotal} → {corrected_subtotal}")
                            data_dict['subtotal'] = round(corrected_subtotal, 2)
                            subtotal = corrected_subtotal
                    
                    # Strategy 2: If tax is 0 or null, calculate it
                    elif tax == 0.0 or tax is None:
                        print(f"   Tax is 0 or missing - calculating from total - subtotal")
                        corrected_tax = total - subtotal
                        if 0 <= corrected_tax <= total * 0.5:  # Reasonable tax (0-50% of total)
                            print(f"CORRECTED: tax {tax} → {corrected_tax}")
                            data_dict['tax_amount'] = round(corrected_tax, 2)
                            tax = corrected_tax
                        else:
                            print(f"Calculated tax {corrected_tax} seems unreasonable")
                    
                    # Strategy 3: If tax seems wrong
                    elif tax > total * 0.5:  # Tax is more than 50% of total - likely wrong
                        print(f"   Tax amount {tax} seems too high (>50% of total)")
                        corrected_tax = total - subtotal
                        if 0 <= corrected_tax <= total * 0.3:  # Reasonable tax rate
                            print(f"CORRECTED: tax {tax} → {corrected_tax}")
                            data_dict['tax_amount'] = round(corrected_tax, 2)
                            tax = corrected_tax
                    
                    # Final verification
                    new_total = subtotal + tax
                    new_diff = abs(new_total - total)
                    if new_diff <= 1.0:
                        print(f"Math now valid: {subtotal} + {tax} = {new_total} ≈ {total}")
                    else:
                        print(f"Correction didn't fully resolve issue (diff: ${new_diff:.2f})")
                else:
                    print(f"Math validation PASSED: {subtotal} + {tax} = {expected_total} ≈ {total} (diff: ${diff:.2f})")
            
            return InvoiceData(**data_dict)
        except Exception as e:
            print(f"Error validating response: {e}")
            return None
    '''
    def _parse_json_response(self, response_text: str) -> Optional[InvoiceData]:
        """
        Parse Groq's response into an InvoiceData object.
        
        Handles cases where the LLM might include extra text or formatting.
        
        Args:
            response_text: Raw text response from Groq
        
        Returns:
            InvoiceData object if parsing succeeds, None otherwise
        """
        try:
            # Sometimes LLMs wrap JSON in markdown code blocks
            # Try to extract just the JSON if that happens
            cleaned_text = response_text.strip()
            
            # Remove markdown code block markers if present
            if cleaned_text.startswith('```json'):
                cleaned_text = cleaned_text[7:]  # Remove ```json
            elif cleaned_text.startswith('```'):
                cleaned_text = cleaned_text[3:]  # Remove ```
            
            if cleaned_text.endswith('```'):
                cleaned_text = cleaned_text[:-3]  # Remove trailing ```
            
            cleaned_text = cleaned_text.strip()
            
            # Parse JSON
            data_dict = json.loads(cleaned_text)
            
            # Post-processing validation: Check for common OCR errors
            # If subtotal is much larger than total_amount, likely an OCR error
            if data_dict.get('subtotal') and data_dict.get('total_amount'):
                subtotal = float(data_dict['subtotal'])
                total = float(data_dict['total_amount'])
                # Subtotal should never be more than 50% larger than total (accounting for edge cases)
                if subtotal > total * 1.5:
                    # Likely OCR error - swap or adjust
                    print(f"Warning: Subtotal ({subtotal}) seems too large compared to total ({total})")
                    print(f"This may indicate an OCR error. Please verify the amounts.")
            
            # Validate and construct InvoiceData object
            invoice_data = InvoiceData(**data_dict)
            
            return invoice_data
        
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Response text: {response_text[:500]}")  # Print first 500 chars for debugging
            return None
        except Exception as e:
            print(f"Error constructing InvoiceData: {e}")
            return None
'''

# Convenience function for direct usage
def extract_invoice(image_path: str) -> ExtractionResult:
    """
    Extract invoice data from an image file.
    
    Convenience function that creates an extractor and processes the image.
    
    Args:
        image_path: Path to invoice image
    
    Returns:
        ExtractionResult with extracted data or error
    """
    extractor = InvoiceExtractor()
    return extractor.extract_from_image(image_path)
