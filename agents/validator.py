"""
Agent 2: Invoice Validator

This agent validates extracted invoice data for accuracy, completeness,
and logical consistency. It acts as a quality control layer after extraction.

Key Validation Checks:
1. Completeness: Required fields are present
2. Format: Dates, amounts, and IDs follow correct patterns
3. Mathematical consistency: Subtotal + tax = total
4. Business logic: Due date after invoice date, positive amounts, etc.
5. Data quality: Reasonable values, no obvious errors

The validator doesn't just pass/fail - it provides detailed feedback
about what's wrong and how confident it is in the extraction.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pydantic import BaseModel

from models.invoice import InvoiceData


class ValidationIssue(BaseModel):
    """Represents a single validation issue found in the invoice data."""
    
    field: str  # Which field has the issue
    severity: str  # "error", "warning", or "info"
    message: str  # Description of the issue
    current_value: Optional[Any] = None  # The problematic value
    expected_value: Optional[Any] = None  # What it should be (if applicable)


class ValidationResult(BaseModel):
    """Result of validating an invoice."""
    
    is_valid: bool  # Overall validation status
    confidence_score: float  # 0.0 to 1.0, how confident we are in the data
    issues: List[ValidationIssue] = []  # List of all validation issues
    summary: str  # Human-readable summary
    
    # Counts for quick overview
    error_count: int = 0
    warning_count: int = 0
    info_count: int = 0


class InvoiceValidator:
    """
    Validates extracted invoice data for accuracy and completeness.
    
    This is Agent 2 in the multi-agent pipeline.
    """
    
    # Required fields that must be present
    REQUIRED_FIELDS = ['vendor_name', 'invoice_number', 'total_amount']
    
    # Highly recommended fields (warnings if missing)
    RECOMMENDED_FIELDS = ['invoice_date', 'currency']
    
    # Maximum reasonable values (to catch OCR errors)
    MAX_REASONABLE_AMOUNT = 1_000_000  # $1M
    MAX_REASONABLE_QUANTITY = 10_000
    MAX_REASONABLE_UNIT_PRICE = 100_000
    
    def __init__(self):
        """Initialize the validator."""
        pass
    
    def validate(self, invoice_data: InvoiceData) -> ValidationResult:
        """
        Validate invoice data and return detailed results.
        
        Args:
            invoice_data: Extracted invoice data to validate
        
        Returns:
            ValidationResult with issues and confidence score
        """
        issues: List[ValidationIssue] = []
        
        # Run all validation checks
        issues.extend(self._check_required_fields(invoice_data))
        issues.extend(self._check_recommended_fields(invoice_data))
        issues.extend(self._check_date_formats(invoice_data))
        issues.extend(self._check_date_logic(invoice_data))
        issues.extend(self._check_amounts(invoice_data))
        issues.extend(self._check_mathematical_consistency(invoice_data))
        issues.extend(self._check_line_items(invoice_data))
        issues.extend(self._check_currency(invoice_data))
        
        # Count issues by severity
        error_count = sum(1 for issue in issues if issue.severity == "error")
        warning_count = sum(1 for issue in issues if issue.severity == "warning")
        info_count = sum(1 for issue in issues if issue.severity == "info")
        
        # Calculate confidence score (1.0 = perfect, 0.0 = unusable)
        confidence_score = self._calculate_confidence(error_count, warning_count, info_count)
        
        # Determine overall validity (no errors = valid)
        is_valid = error_count == 0
        
        # Generate summary
        summary = self._generate_summary(is_valid, error_count, warning_count, info_count)
        
        return ValidationResult(
            is_valid=is_valid,
            confidence_score=confidence_score,
            issues=issues,
            summary=summary,
            error_count=error_count,
            warning_count=warning_count,
            info_count=info_count
        )
    
    def _check_required_fields(self, data: InvoiceData) -> List[ValidationIssue]:
        """Check that required fields are present and not None."""
        issues = []
        
        for field in self.REQUIRED_FIELDS:
            value = getattr(data, field, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                issues.append(ValidationIssue(
                    field=field,
                    severity="error",
                    message=f"Required field '{field}' is missing",
                    current_value=value
                ))
        
        return issues
    
    def _check_recommended_fields(self, data: InvoiceData) -> List[ValidationIssue]:
        """Check that recommended fields are present."""
        issues = []
        
        for field in self.RECOMMENDED_FIELDS:
            value = getattr(data, field, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                issues.append(ValidationIssue(
                    field=field,
                    severity="warning",
                    message=f"Recommended field '{field}' is missing",
                    current_value=value
                ))
        
        return issues
    
    def _check_date_formats(self, data: InvoiceData) -> List[ValidationIssue]:
        """Validate date format (YYYY-MM-DD)."""
        issues = []
        
        date_fields = ['invoice_date', 'due_date']
        
        for field in date_fields:
            value = getattr(data, field, None)
            if value:
                try:
                    # Handle both string and date objects
                    if isinstance(value, str):
                        # Try to parse as YYYY-MM-DD
                        datetime.strptime(value, '%Y-%m-%d')
                    elif hasattr(value, 'strftime'):
                        # Already a date/datetime object - that's fine
                        pass
                    else:
                        issues.append(ValidationIssue(
                            field=field,
                            severity="error",
                            message=f"Date is not a valid string or date object",
                            current_value=value
                        ))
                except ValueError:
                    issues.append(ValidationIssue(
                        field=field,
                        severity="error",
                        message=f"Date format invalid (expected YYYY-MM-DD)",
                        current_value=value,
                        expected_value="YYYY-MM-DD format"
                    ))
        
        return issues
    
    def _check_date_logic(self, data: InvoiceData) -> List[ValidationIssue]:
        """Check logical consistency of dates."""
        issues = []
        
        # Due date should be after invoice date
        if data.invoice_date and data.due_date:
            try:
                # Handle both string and date objects
                if isinstance(data.invoice_date, str):
                    invoice_date = datetime.strptime(data.invoice_date, '%Y-%m-%d')
                else:
                    invoice_date = datetime.combine(data.invoice_date, datetime.min.time())
                
                if isinstance(data.due_date, str):
                    due_date = datetime.strptime(data.due_date, '%Y-%m-%d')
                else:
                    due_date = datetime.combine(data.due_date, datetime.min.time())
                
                if due_date < invoice_date:
                    issues.append(ValidationIssue(
                        field="due_date",
                        severity="error",
                        message="Due date is before invoice date",
                        current_value=str(data.due_date),
                        expected_value=f"Date after {data.invoice_date}"
                    ))
            except (ValueError, AttributeError):
                pass  # Already caught by format check
        
        # Invoice date shouldn't be in the future (more than 1 day)
        if data.invoice_date:
            try:
                if isinstance(data.invoice_date, str):
                    invoice_date = datetime.strptime(data.invoice_date, '%Y-%m-%d')
                else:
                    invoice_date = datetime.combine(data.invoice_date, datetime.min.time())
                
                today = datetime.now()
                
                if invoice_date > today:
                    issues.append(ValidationIssue(
                        field="invoice_date",
                        severity="warning",
                        message="Invoice date is in the future",
                        current_value=str(data.invoice_date)
                    ))
            except (ValueError, AttributeError):
                pass
        
        return issues
    
    def _check_amounts(self, data: InvoiceData) -> List[ValidationIssue]:
        """Validate monetary amounts."""
        issues = []
        
        # Check that amounts are positive and reasonable
        amount_fields = {
            'subtotal': data.subtotal,
            'tax_amount': data.tax_amount,
            'total_amount': data.total_amount
        }
        
        for field, value in amount_fields.items():
            if value is not None:
                try:
                    amount = Decimal(str(value))
                    
                    # Should be positive
                    if amount < 0:
                        issues.append(ValidationIssue(
                            field=field,
                            severity="error",
                            message=f"{field} is negative",
                            current_value=value
                        ))
                    
                    # Should be reasonable (not absurdly large)
                    if amount > self.MAX_REASONABLE_AMOUNT:
                        issues.append(ValidationIssue(
                            field=field,
                            severity="warning",
                            message=f"{field} seems unusually large",
                            current_value=value
                        ))
                except (InvalidOperation, ValueError):
                    issues.append(ValidationIssue(
                        field=field,
                        severity="error",
                        message=f"{field} is not a valid number",
                        current_value=value
                    ))
        
        return issues
    
    def _check_mathematical_consistency(self, data: InvoiceData) -> List[ValidationIssue]:
        """Check if subtotal + tax = total."""
        issues = []
        
        if data.subtotal is not None and data.tax_amount is not None and data.total_amount is not None:
            try:
                subtotal = Decimal(str(data.subtotal))
                tax = Decimal(str(data.tax_amount))
                total = Decimal(str(data.total_amount))
                
                expected_total = subtotal + tax
                
                # Allow small rounding differences (up to 0.02)
                difference = abs(total - expected_total)
                
                if difference > Decimal('0.02'):
                    issues.append(ValidationIssue(
                        field="total_amount",
                        severity="warning",
                        message=f"Total amount doesn't match subtotal + tax (difference: {difference})",
                        current_value=str(total),
                        expected_value=str(expected_total)
                    ))
            except (InvalidOperation, ValueError):
                pass  # Already caught by amount check
        
        return issues
    
    def _check_line_items(self, data: InvoiceData) -> List[ValidationIssue]:
        """Validate line items."""
        issues = []
        
        if not data.line_items or len(data.line_items) == 0:
            issues.append(ValidationIssue(
                field="line_items",
                severity="info",
                message="No line items extracted",
                current_value=0
            ))
            return issues
        
        # Validate each line item
        for i, item in enumerate(data.line_items):
            # Check quantities
            if item.quantity is not None:
                if item.quantity <= 0:
                    issues.append(ValidationIssue(
                        field=f"line_items[{i}].quantity",
                        severity="warning",
                        message=f"Line item {i+1} has non-positive quantity",
                        current_value=item.quantity
                    ))
                elif item.quantity > self.MAX_REASONABLE_QUANTITY:
                    issues.append(ValidationIssue(
                        field=f"line_items[{i}].quantity",
                        severity="info",
                        message=f"Line item {i+1} has unusually large quantity",
                        current_value=item.quantity
                    ))
            
            # Check unit prices
            if item.unit_price is not None:
                try:
                    price = Decimal(str(item.unit_price))
                    if price < 0:
                        issues.append(ValidationIssue(
                            field=f"line_items[{i}].unit_price",
                            severity="warning",
                            message=f"Line item {i+1} has negative unit price",
                            current_value=item.unit_price
                        ))
                    elif price > self.MAX_REASONABLE_UNIT_PRICE:
                        issues.append(ValidationIssue(
                            field=f"line_items[{i}].unit_price",
                            severity="info",
                            message=f"Line item {i+1} has unusually high unit price",
                            current_value=item.unit_price
                        ))
                except (InvalidOperation, ValueError):
                    issues.append(ValidationIssue(
                        field=f"line_items[{i}].unit_price",
                        severity="error",
                        message=f"Line item {i+1} unit price is not a valid number",
                        current_value=item.unit_price
                    ))
            
            # Check line item math: quantity × unit_price = amount
            if item.quantity is not None and item.unit_price is not None and item.amount is not None:
                try:
                    qty = Decimal(str(item.quantity))
                    price = Decimal(str(item.unit_price))
                    amount = Decimal(str(item.amount))
                    
                    expected_amount = qty * price
                    difference = abs(amount - expected_amount)
                    
                    if difference > Decimal('0.02'):
                        issues.append(ValidationIssue(
                            field=f"line_items[{i}].amount",
                            severity="warning",
                            message=f"Line item {i+1} amount doesn't match qty × price",
                            current_value=str(amount),
                            expected_value=str(expected_amount)
                        ))
                except (InvalidOperation, ValueError):
                    pass
        
        return issues
    
    def _check_currency(self, data: InvoiceData) -> List[ValidationIssue]:
        """Validate currency code."""
        issues = []
        
        if data.currency:
            # Common currency codes
            valid_currencies = ['USD', 'EUR', 'GBP', 'JPY', 'CAD', 'AUD', 'CHF', 'CNY', 'INR']
            
            if data.currency.upper() not in valid_currencies:
                issues.append(ValidationIssue(
                    field="currency",
                    severity="info",
                    message=f"Unusual currency code: {data.currency}",
                    current_value=data.currency
                ))
        
        return issues
    
    def _calculate_confidence(self, errors: int, warnings: int, infos: int) -> float:
        """
        Calculate confidence score based on validation issues.
        
        Score calculation:
        - Start at 1.0 (100% confidence)
        - Each error: -0.20
        - Each warning: -0.05
        - Each info: -0.01
        - Minimum: 0.0
        """
        score = 1.0
        score -= errors * 0.20
        score -= warnings * 0.05
        score -= infos * 0.01
        
        return max(0.0, min(1.0, score))
    
    def _generate_summary(self, is_valid: bool, errors: int, warnings: int, infos: int) -> str:
        """Generate human-readable summary."""
        if is_valid and warnings == 0 and infos == 0:
            return "✅ Invoice data is valid and complete"
        elif is_valid and warnings == 0:
            return f"✅ Invoice data is valid ({infos} minor notes)"
        elif is_valid:
            return f"⚠️ Invoice data is valid but has {warnings} warnings"
        else:
            return f"❌ Invoice data has {errors} errors and cannot be processed"


# Convenience function
def validate_invoice(invoice_data: InvoiceData) -> ValidationResult:
    """
    Validate invoice data.
    
    Convenience function that creates a validator and processes the data.
    
    Args:
        invoice_data: Extracted invoice data to validate
    
    Returns:
        ValidationResult with issues and confidence score
    """
    validator = InvoiceValidator()
    return validator.validate(invoice_data)
