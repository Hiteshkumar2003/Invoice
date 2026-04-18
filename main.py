"""
FastAPI Web Interface for Invoice Processing Pipeline

This is Phase 4 of the multi-agent invoice processing system.
It provides REST API endpoints to:
1. Upload and process invoices (extraction + validation)
2. Query stored invoices with semantic search
3. Ask natural language questions about invoices
4. View database statistics

Run with: uvicorn main:app --reload
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import tempfile
import os
from pathlib import Path
from typing import List
import logging

from api.models import (
    UploadResponse, ExtractionResponse, SearchResponse, AnswerResponse,
    DatabaseStatsResponse, HealthResponse, QueryRequest, QuestionRequest,
    InvoiceDataResponse, ValidationResponse, SearchResultResponse,
    LineItemResponse, ValidationIssueResponse
)
from agents import InvoiceExtractor, InvoiceValidator, InvoiceRAGAgent
from agents.sql_agent import TextToSQLAgent
from config.settings import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Invoice Processing API",
    description="Multi-agent pipeline for extracting, validating, and querying invoice data",
    version="1.0.0",
    docs_url="/docs",
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize agents (will be initialized on startup)
extractor = None
validator = None
rag_agent = None
sql_agent = None


@app.on_event("startup")
async def startup_event():
    """
    Pre-initialize all agents on startup to avoid slow first requests.
    Uses try-except for each agent so one failure doesn't crash the entire app.
    """
    global extractor, validator, rag_agent, sql_agent
    
    logger.info("🚀 Initializing agents on startup...")
    
    # Initialize extractor (this will pre-load EasyOCR models)
    try:
        logger.info("Initializing Invoice Extractor (this may take 30-60 seconds on first run)...")
        extractor = InvoiceExtractor()
        logger.info("✅ Invoice Extractor initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize Invoice Extractor: {e}")
        extractor = None
    
    # Initialize validator
    try:
        logger.info("Initializing Invoice Validator...")
        validator = InvoiceValidator()
        logger.info("✅ Invoice Validator initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize Invoice Validator: {e}")
        validator = None
    
    # Initialize RAG agent
    try:
        logger.info("Initializing RAG Agent (may download embedding models)...")
        rag_agent = InvoiceRAGAgent()
        logger.info("✅ RAG Agent initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize RAG Agent: {e}")
        rag_agent = None
    
    # Initialize SQL agent (may fail if PostgreSQL not configured)
    try:
        logger.info("Initializing Text-to-SQL Agent...")
        sql_agent = TextToSQLAgent()
        logger.info("✅ Text-to-SQL agent initialized")
    except Exception as e:
        logger.warning(f"⚠️ Text-to-SQL agent not available: {e}")
        sql_agent = None
    
    logger.info("🎉 Startup complete!")


# ============================================================================
# Helper Functions
# ============================================================================

def convert_extraction_to_response(extraction_result) -> ExtractionResponse:
    """Convert internal ExtractionResult to API response model."""
    if not extraction_result.success:
        return ExtractionResponse(
            success=False,
            error_message=extraction_result.error_message,
            raw_text=extraction_result.raw_response
        )
    
    # Convert invoice data
    invoice_data = None
    if extraction_result.data:
        line_items = [
            LineItemResponse(
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                amount=item.amount
            )
            for item in (extraction_result.data.line_items or [])
        ]
        
        invoice_data = InvoiceDataResponse(
            vendor_name=extraction_result.data.vendor_name,
            invoice_number=extraction_result.data.invoice_number,
            invoice_date=extraction_result.data.invoice_date,
            due_date=extraction_result.data.due_date,
            subtotal=extraction_result.data.subtotal,
            tax_amount=extraction_result.data.tax_amount,
            total_amount=extraction_result.data.total_amount,
            currency=extraction_result.data.currency,
            line_items=line_items
        )
    
    return ExtractionResponse(
        success=True,
        invoice_data=invoice_data,
        raw_text=extraction_result.raw_response
    )


def convert_validation_to_response(validation_result) -> ValidationResponse:
    """Convert internal ValidationResult to API response model."""
    issues = [
        ValidationIssueResponse(
            field=issue.field,
            severity=issue.severity,
            message=issue.message,
            current_value=issue.current_value,
            expected_value=issue.expected_value
        )
        for issue in validation_result.issues
    ]
    
    return ValidationResponse(
        is_valid=validation_result.is_valid,
        confidence_score=validation_result.confidence_score,
        issues=issues,
        summary=validation_result.summary,
        error_count=validation_result.error_count,
        warning_count=validation_result.warning_count,
        info_count=validation_result.info_count
    )


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", response_model=HealthResponse)
async def root():
    """
    Health check endpoint.
    
    Returns system status and available agents.
    """
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        agents={
            "extractor": "InvoiceExtractor (EasyOCR + Groq)",
            "validator": "InvoiceValidator",
            "rag": "InvoiceRAGAgent (ChromaDB + Groq)"
        }
    )


@app.post("/upload", response_model=UploadResponse)
async def upload_invoice(
    file: UploadFile = File(...),
    store: bool = True
):
    """
    Upload and process an invoice (PDF or image).
    
    Steps:
    1. Extract data from invoice (OCR + LLM)
    2. Validate extracted data
    3. Store in ChromaDB (if store=True)
    
    Args:
        file: Invoice file (PDF, PNG, JPG, etc.)
        store: Whether to store in database (default: True)
    
    Returns:
        Complete extraction and validation results
    """
    logger.info(f"📥 Upload request received - File: {file.filename}, Content-Type: {file.content_type}")
    
    # Check if agents are initialized
    if extractor is None or validator is None or rag_agent is None:
        raise HTTPException(
            status_code=503, 
            detail="Service starting up, agents not yet initialized. Please try again in a few seconds."
        )
    
    try:
        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        logger.info(f"Processing uploaded file: {file.filename}")
        
        # Step 1: Extract data
        extraction_result = extractor.extract_from_image(tmp_path)
        extraction_response = convert_extraction_to_response(extraction_result)
        
        # Clean up temp file
        os.unlink(tmp_path)
        
        if not extraction_result.success:
            return UploadResponse(
                success=False,
                invoice_id="",
                extraction=extraction_response,
                stored=False,
                message=f"Extraction failed: {extraction_result.error_message}"
            )
        
        # Step 2: Validate data
        logger.info("🔍 Starting validation...")
        validation_result = validator.validate(extraction_result.data)
        extraction_response.validation = convert_validation_to_response(validation_result)
        logger.info(f"✅ Validation complete: {validation_result.summary}")
        
        # Step 3: Store in database (if requested)
        invoice_id = ""
        stored = False
        postgres_id = None
        
        if store and extraction_result.data:
            # Store in ChromaDB for vector search
            try:
                logger.info("💾 Starting ChromaDB storage...")
                invoice_id = rag_agent.store_invoice(extraction_result.data)
                stored = True
                logger.info(f"✅ Stored invoice in ChromaDB with ID: {invoice_id}")
            except Exception as e:
                logger.error(f"❌ ChromaDB storage failed: {e}")
                # Continue anyway - extraction was successful
                stored = False
            
            # Also store in PostgreSQL for SQL queries
            try:
                logger.info("💾 Starting PostgreSQL storage...")
                postgres_id = rag_agent.store_in_postgres(extraction_result.data)
                if postgres_id:
                    logger.info(f"✅ Stored invoice in PostgreSQL with ID: {postgres_id}")
            except Exception as e:
                logger.warning(f"Could not store in PostgreSQL: {e}")
        
        logger.info("📤 Preparing response...")
        return UploadResponse(
            success=True,
            invoice_id=invoice_id,
            extraction=extraction_response,
            stored=stored,
            message=f"Invoice processed successfully. Validation: {validation_result.summary}"
        )
    
    except Exception as e:
        logger.error(f"❌ Error processing upload: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search", response_model=SearchResponse)
async def search_invoices(request: QueryRequest):
    """
    Semantic search across stored invoices.
    
    Uses vector embeddings to find invoices similar to the query.
    
    Args:
        request: Search query and number of results
    
    Returns:
        List of matching invoices with similarity scores
    """
    if rag_agent is None:
        raise HTTPException(status_code=503, detail="RAG agent not initialized yet")
    
    try:
        results = rag_agent.search(request.query, n_results=request.n_results)
        
        search_results = []
        for i, invoice_id in enumerate(results['ids'][0]):
            search_results.append(SearchResultResponse(
                invoice_id=invoice_id,
                distance=results['distances'][0][i],
                metadata=results['metadatas'][0][i],
                document=results['documents'][0][i]
            ))
        
        return SearchResponse(
            success=True,
            query=request.query,
            results=search_results,
            count=len(search_results)
        )
    
    except Exception as e:
        logger.error(f"Error searching invoices: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ask", response_model=AnswerResponse)
async def ask_question(request: QuestionRequest):
    """
    Ask a natural language question about stored invoices.
    
    Uses RAG (Retrieval-Augmented Generation) to answer questions
    based on relevant invoice data.
    
    Args:
        request: Natural language question and context size
    
    Returns:
        Answer with supporting context
    """
    if rag_agent is None:
        return AnswerResponse(
            success=False,
            question=request.question,
            answer="",
            error_message="RAG agent not initialized yet"
        )
    
    try:
        answer, context = rag_agent.answer_question(
            request.question,
            n_results=request.n_context
        )
        
        # Format context for response
        context_invoices = []
        for i, invoice_id in enumerate(context['ids'][0]):
            context_invoices.append({
                "invoice_id": invoice_id,
                "metadata": context['metadatas'][0][i],
                "relevance": 1.0 - context['distances'][0][i]  # Convert distance to relevance
            })
        
        return AnswerResponse(
            success=True,
            question=request.question,
            answer=answer,
            context_invoices=context_invoices
        )
    
    except Exception as e:
        logger.error(f"Error answering question: {str(e)}")
        return AnswerResponse(
            success=False,
            question=request.question,
            answer="",
            error_message=str(e)
        )


@app.post("/sql-query")
async def sql_query(request: QuestionRequest):
    """
    Execute natural language SQL queries against PostgreSQL.
    
    Converts questions like "Show all invoices from SuperStore" to SQL
    and returns the results.
    
    Args:
        request: Question request with natural language query
    
    Returns:
        SQL query result
    """
    if sql_agent is None:
        raise HTTPException(
            status_code=503,
            detail="Text-to-SQL feature not available. PostgreSQL may not be configured."
        )
    
    try:
        result = sql_agent.query(request.question)
        
        return {
            "success": result["success"],
            "question": result["question"],
            "answer": result["answer"],
            "query_type": "sql"
        }
    
    except Exception as e:
        logger.error(f"Error executing SQL query: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats", response_model=DatabaseStatsResponse)
async def get_stats():
    """
    Get database statistics.
    
    Returns:
        Total invoice count and database information
    """
    if rag_agent is None:
        raise HTTPException(status_code=503, detail="RAG agent not initialized yet")
    
    try:
        stats = rag_agent.get_stats()
        return DatabaseStatsResponse(
            total_invoices=stats['total_invoices'],
            collection_name=stats['collection_name'],
            database_path=stats['database_path']
        )
    
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/reset")
async def reset_database():
    """
    Reset the database (delete all invoices).
    
    ⚠️ WARNING: This is destructive and cannot be undone!
    """
    if rag_agent is None:
        raise HTTPException(status_code=503, detail="RAG agent not initialized yet")
    
    try:
        rag_agent.collection.delete(where={})
        return {"message": "Database reset successfully", "invoices_deleted": "all"}
    
    except Exception as e:
        logger.error(f"Error resetting database: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Entry Point
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
