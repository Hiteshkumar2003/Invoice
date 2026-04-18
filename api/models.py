"""
API Models for FastAPI requests and responses.

These models define the contract between the frontend and backend,
separate from the internal invoice models used by agents.
"""

from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field
from datetime import date
from decimal import Decimal


# ============================================================================
# Request Models
# ============================================================================

class QueryRequest(BaseModel):
    """Request model for semantic search queries."""
    query: str = Field(..., description="Search query text")
    n_results: int = Field(5, description="Number of results to return", ge=1, le=50)


class QuestionRequest(BaseModel):
    """Request model for natural language Q&A."""
    question: str = Field(..., description="Natural language question about invoices")
    n_context: int = Field(3, description="Number of invoices to use as context", ge=1, le=10)


# ============================================================================
# Response Models
# ============================================================================

class LineItemResponse(BaseModel):
    """Response model for a line item."""
    description: Optional[str]
    quantity: Optional[float]
    unit_price: Optional[Decimal]
    amount: Optional[Decimal]


class InvoiceDataResponse(BaseModel):
    """Response model for extracted invoice data."""
    vendor_name: Optional[str]
    invoice_number: Optional[str]
    invoice_date: Optional[date]
    due_date: Optional[date]
    subtotal: Optional[Decimal]
    tax_amount: Optional[Decimal]
    total_amount: Optional[Decimal]
    currency: Optional[str]
    line_items: List[LineItemResponse] = []


class ValidationIssueResponse(BaseModel):
    """Response model for a validation issue."""
    field: str
    severity: str
    message: str
    current_value: Optional[Any] = None
    expected_value: Optional[Any] = None


class ValidationResponse(BaseModel):
    """Response model for validation results."""
    is_valid: bool
    confidence_score: float
    issues: List[ValidationIssueResponse] = []
    summary: str
    error_count: int = 0
    warning_count: int = 0
    info_count: int = 0


class ExtractionResponse(BaseModel):
    """Response model for invoice extraction."""
    success: bool
    invoice_data: Optional[InvoiceDataResponse] = None
    validation: Optional[ValidationResponse] = None
    raw_text: Optional[str] = None
    error_message: Optional[str] = None


class UploadResponse(BaseModel):
    """Response model for invoice upload and processing."""
    success: bool
    invoice_id: str
    extraction: ExtractionResponse
    stored: bool = False
    message: str


class SearchResultResponse(BaseModel):
    """Response model for a single search result."""
    invoice_id: str
    distance: float
    metadata: Dict[str, Any]
    document: str


class SearchResponse(BaseModel):
    """Response model for semantic search."""
    success: bool
    query: str
    results: List[SearchResultResponse] = []
    count: int


class AnswerResponse(BaseModel):
    """Response model for Q&A."""
    success: bool
    question: str
    answer: str
    context_invoices: List[Dict[str, Any]] = []
    error_message: Optional[str] = None


class DatabaseStatsResponse(BaseModel):
    """Response model for database statistics."""
    total_invoices: int
    collection_name: str
    database_path: str


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    version: str
    agents: Dict[str, str]
