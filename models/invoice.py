"""
Pydantic models for invoice data structures.

These models define the exact schema for invoice data throughout the system.
Using Pydantic ensures type safety, automatic validation, and clear documentation
of what data each agent produces and consumes.
"""

from datetime import date
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal


class LineItem(BaseModel):
    """
    Represents a single line item on an invoice.
    
    Each line item is a product or service with its own description,
    quantity, unit price, and total amount.
    """
    description: Optional[str] = Field(
        None,
        description="Description of the product or service"
    )
    quantity: Optional[float] = Field(
        None,
        description="Quantity of items",
        ge=0  # Must be >= 0
    )
    unit_price: Optional[Decimal] = Field(
        None,
        description="Price per unit",
    )
    amount: Optional[Decimal] = Field(
        None,
        description="Total amount for this line item",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "description": "Cloud Server - Standard Instance",
                "quantity": 720.0,
                "unit_price": 0.12,
                "amount": 86.40
            }
        }


class InvoiceData(BaseModel):
    """
    The core structured data extracted from an invoice.
    
    This is the schema that Agent 1 (Extractor) must return.
    All downstream agents and storage systems depend on this structure.
    
    Design decisions:
    - Fields are Optional because not all invoices contain all fields
    - Decimal type for money to avoid floating-point precision issues
    - date type for proper date handling and validation
    - line_items as a list because invoices often have multiple items
    """
    vendor_name: Optional[str] = Field(
        None,
        description="Name of the vendor/supplier"
    )
    invoice_number: Optional[str] = Field(
        None,
        description="Unique invoice identifier from the vendor"
    )
    invoice_date: Optional[date] = Field(
        None,
        description="Date the invoice was issued"
    )
    due_date: Optional[date] = Field(
        None,
        description="Payment due date"
    )
    subtotal: Optional[Decimal] = Field(
        None,
        description="Subtotal before tax",
    )
    tax_amount: Optional[Decimal] = Field(
        None,
        description="Total tax amount",
    )
    total_amount: Optional[Decimal] = Field(
        None,
        description="Final total amount due",
    )
    currency: Optional[str] = Field(
        "USD",
        description="Currency code (ISO 4217)",
        max_length=3
    )
    line_items: Optional[List[LineItem]] = Field(
        default_factory=list,
        description="List of individual line items"
    )

    @field_validator('currency')
    @classmethod
    def currency_uppercase(cls, v: Optional[str]) -> Optional[str]:
        """Ensure currency codes are always uppercase."""
        return v.upper() if v else v

    class Config:
        json_schema_extra = {
            "example": {
                "vendor_name": "Amazon Web Services",
                "invoice_number": "INV-2026-04-001",
                "invoice_date": "2026-04-01",
                "due_date": "2026-04-30",
                "subtotal": 1250.00,
                "tax_amount": 125.00,
                "total_amount": 1375.00,
                "currency": "USD",
                "line_items": [
                    {
                        "description": "EC2 Compute",
                        "quantity": 720.0,
                        "unit_price": 0.12,
                        "amount": 86.40
                    }
                ]
            }
        }


class ExtractionResult(BaseModel):
    """
    The complete result returned by the Extractor agent.
    
    Contains both the extracted data and metadata about the extraction process.
    This allows downstream components to know whether extraction succeeded
    and handle failures gracefully.
    """
    success: bool = Field(
        description="Whether extraction completed successfully"
    )
    data: Optional[InvoiceData] = Field(
        None,
        description="The extracted invoice data (null if extraction failed)"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error description if extraction failed"
    )
    raw_response: Optional[str] = Field(
        None,
        description="Raw LLM response for debugging (optional)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "data": {
                    "vendor_name": "Amazon Web Services",
                    "invoice_number": "INV-2026-04-001",
                    "total_amount": 1375.00
                },
                "error_message": None
            }
        }
