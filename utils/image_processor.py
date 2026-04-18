"""
Image processing utilities for invoice documents.

Handles conversion of various document formats (PDF, images) into
a standardized format that can be processed by Vision APIs.

Key functions:
- PDF to image conversion using PyMuPDF (no poppler required)
- Image format validation
- Image optimization for API transmission
"""

from pathlib import Path
from typing import Optional
from PIL import Image
import io


class ImageProcessor:
    """
    Handles image processing and format conversion for invoice documents.
    """
    
    # Supported image formats for Vision APIs
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    
    # Maximum image dimensions (to avoid API limits and reduce costs)
    MAX_WIDTH = 2048
    MAX_HEIGHT = 2048
    
    @staticmethod
    def is_supported_image(file_path: str) -> bool:
        """
        Check if a file is a supported image format.
        
        Args:
            file_path: Path to the file
        
        Returns:
            True if the file extension is supported
        """
        path = Path(file_path)
        return path.suffix.lower() in ImageProcessor.SUPPORTED_FORMATS
    
    @staticmethod
    def optimize_image(image_path: str, output_path: Optional[str] = None) -> str:
        """
        Optimize an image for API transmission.
        
        Reduces image size if it exceeds max dimensions while preserving
        aspect ratio and quality.
        
        Args:
            image_path: Path to input image
            output_path: Path for optimized output (defaults to overwriting input)
        
        Returns:
            Path to the optimized image
        """
        try:
            # Load image
            img = Image.open(image_path)
            
            # Check if resizing is needed
            if img.width > ImageProcessor.MAX_WIDTH or img.height > ImageProcessor.MAX_HEIGHT:
                # Calculate new dimensions maintaining aspect ratio
                ratio = min(
                    ImageProcessor.MAX_WIDTH / img.width,
                    ImageProcessor.MAX_HEIGHT / img.height
                )
                new_width = int(img.width * ratio)
                new_height = int(img.height * ratio)
                
                # Resize with high-quality resampling
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Convert RGBA to RGB if needed (for JPEG compatibility)
            if img.mode == 'RGBA':
                # Create white background
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[3])  # Use alpha channel as mask
                img = background
            
            # Determine output path
            save_path = output_path or image_path
            
            # Save optimized image
            img.save(save_path, quality=95, optimize=True)
            
            return save_path
        
        except Exception as e:
            raise ValueError(f"Failed to optimize image: {str(e)}")
    
    @staticmethod
    def pdf_to_image(pdf_path: str, output_dir: Optional[str] = None, page: int = 0) -> str:
        """
        Convert a PDF page to an image using PyMuPDF.
        
        Most invoices are single-page PDFs. This function extracts the first
        page (or specified page) and converts it to a PNG image.
        
        Args:
            pdf_path: Path to PDF file
            output_dir: Directory to save image (defaults to same as PDF)
            page: Page number to convert (0-indexed, default is first page)
        
        Returns:
            Path to the generated image file
        
        Note: Uses PyMuPDF (fitz) which doesn't require poppler.
        """
        try:
            import fitz  # PyMuPDF
        except ImportError:
            raise ImportError(
                "PyMuPDF is required for PDF conversion. "
                "Install it with: pip install PyMuPDF"
            )
        
        try:
            # Open the PDF
            pdf_document = fitz.open(pdf_path)
            
            # Check if page exists
            if page >= len(pdf_document):
                raise ValueError(f"Page {page} does not exist in PDF (total pages: {len(pdf_document)})")
            
            # Get the specified page
            pdf_page = pdf_document[page]
            
            # Convert page to image (pixmap)
            # Increase resolution with matrix for better quality
            zoom = 2  # Zoom factor for better quality
            mat = fitz.Matrix(zoom, zoom)
            pix = pdf_page.get_pixmap(matrix=mat)
            
            # Determine output path
            pdf_path_obj = Path(pdf_path)
            if output_dir:
                output_dir_obj = Path(output_dir)
                output_dir_obj.mkdir(parents=True, exist_ok=True)
            else:
                output_dir_obj = pdf_path_obj.parent
            
            # Create output filename
            output_filename = f"{pdf_path_obj.stem}_page{page}.png"
            output_path = output_dir_obj / output_filename
            
            # Save as PNG
            pix.save(str(output_path))
            
            # Close the PDF
            pdf_document.close()
            
            # Optimize the image
            optimized_path = ImageProcessor.optimize_image(str(output_path))
            
            return optimized_path
        
        except Exception as e:
            raise ValueError(f"Failed to convert PDF to image: {str(e)}")
    
    @staticmethod
    @staticmethod
    def prepare_invoice_image(file_path: str, output_dir: Optional[str] = None) -> str:
        """
        Prepare any invoice file (PDF or image) for processing.
        
        This is the main entry point for file preparation:
        - If it's a PDF, convert to image using PyMuPDF
        - If it's an image, optimize it
        - Return path to the processed image ready for Vision API
        
        Args:
            file_path: Path to invoice file (PDF or image)
            output_dir: Directory for processed files
        
        Returns:
            Path to the prepared image file
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Check if it's a PDF
        if path.suffix.lower() == '.pdf':
            return ImageProcessor.pdf_to_image(str(path), output_dir)
        
        # Check if it's a supported image
        elif ImageProcessor.is_supported_image(str(path)):
            # Copy to output dir if specified
            if output_dir:
                output_dir_obj = Path(output_dir)
                output_dir_obj.mkdir(parents=True, exist_ok=True)
                output_path = output_dir_obj / path.name
                
                # Copy and optimize
                img = Image.open(path)
                img.save(str(output_path))
                return ImageProcessor.optimize_image(str(output_path))
            else:
                # Optimize in place
                return ImageProcessor.optimize_image(str(path))
        
        else:
            raise ValueError(
                f"Unsupported file format: {path.suffix}. "
                f"Supported formats: {', '.join(ImageProcessor.SUPPORTED_FORMATS)} and .pdf"
            )
