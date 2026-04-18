"""
OCR processing utilities using EasyOCR.

This module handles text extraction from invoice images using EasyOCR,
a free and open-source OCR library that requires no external dependencies
like Tesseract.

Key features:
- Pure Python implementation (no Tesseract installation required)
- Supports multiple languages
- Works with images and PDFs (via PyMuPDF conversion)
- Optimized for invoice text extraction
"""

from pathlib import Path
from typing import List, Optional
from PIL import Image
import easyocr
import io


class OCRProcessor:
    """
    Handles OCR text extraction from invoice images using EasyOCR.
    """
    
    def __init__(self, languages: List[str] = ['en']):
        """
        Initialize the OCR processor.
        
        Args:
            languages: List of language codes for OCR (default: English only)
                      Common codes: 'en' (English), 'es' (Spanish), 'fr' (French)
        
        Note: First initialization downloads language models (~100MB for English)
        """
        print(f"Initializing EasyOCR with languages: {languages}")
        self.reader = easyocr.Reader(languages, gpu=False)  # Set gpu=True if you have CUDA
        print("EasyOCR initialized successfully")
    
    def extract_text_from_image(self, image_path: str, paragraph: bool = True) -> str:
        """
        Extract text from an image file.
        
        Args:
            image_path: Path to the image file (JPG, PNG, etc.)
            paragraph: If True, combines text into paragraphs; if False, line by line
        
        Returns:
            Extracted text as a string
        
        Raises:
            ValueError: If the image file is invalid or OCR fails
        """
        try:
            # Perform OCR
            # detail=0 returns only text (not bounding boxes)
            # paragraph=True groups text into paragraphs
            result = self.reader.readtext(image_path, detail=0, paragraph=paragraph)
            
            # Join all text segments with newlines
            text = "\n".join(result)
            
            return text
        
        except Exception as e:
            raise ValueError(f"OCR extraction failed for {image_path}: {str(e)}")
    
    def extract_text_from_pil_image(self, image: Image.Image, paragraph: bool = True) -> str:
        """
        Extract text from a PIL Image object.
        
        Useful when working with in-memory images or after preprocessing.
        
        Args:
            image: PIL Image object
            paragraph: If True, combines text into paragraphs
        
        Returns:
            Extracted text as a string
        """
        try:
            # Save PIL image to temporary bytes buffer
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='PNG')
            img_byte_arr.seek(0)
            
            # Convert to numpy array for EasyOCR
            import numpy as np
            from PIL import Image as PILImage
            img = PILImage.open(img_byte_arr)
            img_array = np.array(img)
            
            # Perform OCR on numpy array
            result = self.reader.readtext(img_array, detail=0, paragraph=paragraph)
            
            # Join text
            text = "\n".join(result)
            
            return text
        
        except Exception as e:
            raise ValueError(f"OCR extraction failed for PIL image: {str(e)}")
    
    def extract_text_from_pdf(self, pdf_path: str, page: int = 0, paragraph: bool = True) -> str:
        """
        Extract text from a PDF page using OCR.
        
        Converts the PDF page to an image first, then performs OCR.
        
        Args:
            pdf_path: Path to the PDF file
            page: Page number to extract (0-indexed)
            paragraph: If True, combines text into paragraphs
        
        Returns:
            Extracted text as a string
        """
        try:
            import fitz  # PyMuPDF
            
            # Open PDF
            doc = fitz.open(pdf_path)
            
            # Check page number
            if page >= len(doc):
                raise ValueError(f"Page {page} does not exist in PDF (total pages: {len(doc)})")
            
            # Convert page to image
            page_obj = doc[page]
            pix = page_obj.get_pixmap(dpi=300)  # Higher DPI for better OCR accuracy
            
            # Convert to PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            # Extract text using OCR
            text = self.extract_text_from_pil_image(img, paragraph=paragraph)
            
            doc.close()
            
            return text
        
        except Exception as e:
            raise ValueError(f"OCR extraction failed for PDF {pdf_path}: {str(e)}")
    
    def extract_text_from_file(self, file_path: str, paragraph: bool = True) -> str:
        """
        Extract text from any supported file (image or PDF).
        
        Automatically detects file type and uses appropriate extraction method.
        
        Args:
            file_path: Path to the file (image or PDF)
            paragraph: If True, combines text into paragraphs
        
        Returns:
            Extracted text as a string
        """
        path = Path(file_path)
        
        if not path.exists():
            raise ValueError(f"File not found: {file_path}")
        
        # Check file extension
        ext = path.suffix.lower()
        
        if ext == '.pdf':
            return self.extract_text_from_pdf(file_path, paragraph=paragraph)
        elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']:
            return self.extract_text_from_image(file_path, paragraph=paragraph)
        else:
            raise ValueError(f"Unsupported file format: {ext}")


# Singleton instance for reuse across the application
_ocr_processor_instance: Optional[OCRProcessor] = None


def get_ocr_processor(languages: List[str] = ['en']) -> OCRProcessor:
    """
    Get a singleton OCR processor instance.
    
    This avoids re-initializing EasyOCR (and re-downloading models)
    on every call.
    
    Args:
        languages: List of language codes (default: English only)
    
    Returns:
        OCRProcessor instance
    """
    global _ocr_processor_instance
    
    if _ocr_processor_instance is None:
        _ocr_processor_instance = OCRProcessor(languages=languages)
    
    return _ocr_processor_instance
