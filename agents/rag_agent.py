"""
Agent 3: RAG Query Agent

This agent implements Retrieval-Augmented Generation (RAG) for intelligent
querying of invoice data using ChromaDB as a vector database.

Key Features:
1. Stores invoice data in ChromaDB with embeddings
2. Enables semantic search across invoices
3. Answers natural language questions about invoices
4. Retrieves relevant invoices based on context

The RAG agent allows users to ask questions like:
- "Show me all invoices from SuperStore"
- "What's my total spending in March 2012?"
- "Find invoices over $500"
- "Which vendor has the most invoices?"
"""

from typing import List, Optional, Dict, Any
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
import json
from datetime import datetime
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from models.invoice import InvoiceData
from models.database import get_session, Invoice, LineItem
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


class InvoiceRAGAgent:
    """
    RAG agent for intelligent querying of invoice data using ChromaDB.
    
    This is Agent 3 in the multi-agent pipeline.
    """
    
    def __init__(self):
        """Initialize ChromaDB client and collection."""
        logger.info("Initializing ChromaDB client...")
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory,
            settings=Settings(
                anonymized_telemetry=False
            )
        )
        logger.info("ChromaDB client initialized")
        
        # Use default embedding function (sentence transformers)
        # This is free and runs locally
        logger.info("Loading embedding function (this may download models on first run)...")
        self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
        logger.info("Embedding function loaded")
        
        # Get or create collection
        logger.info("Getting or creating ChromaDB collection...")
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection_name,
            embedding_function=self.embedding_function,
            metadata={"description": "Invoice documents for RAG queries"}
        )
        logger.info(f"ChromaDB collection ready: {settings.chroma_collection_name}")
        
        # Initialize Groq for query answering
        logger.info("Initializing Groq LLM for RAG queries...")
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.3
        )
        logger.info("RAG agent fully initialized")
    
    def store_invoice(self, invoice_data: InvoiceData, invoice_id: Optional[str] = None) -> str:
        """
        Store invoice data in ChromaDB with embeddings.
        
        Args:
            invoice_data: Extracted and validated invoice data
            invoice_id: Unique identifier (defaults to invoice_number)
        
        Returns:
            ID of the stored invoice
        """
        logger.info("Starting store_invoice process...")
        
        # Generate unique ID
        if invoice_id is None:
            invoice_id = f"invoice_{invoice_data.invoice_number}_{datetime.now().timestamp()}"
        logger.info(f"Generated invoice ID: {invoice_id}")
        
        # Create searchable document text
        # This combines all important fields for better semantic search
        logger.info("Creating document text for embedding...")
        document_text = self._create_document_text(invoice_data)
        logger.info(f"Document text created ({len(document_text)} chars)")
        
        # Create metadata (structured data for filtering)
        logger.info("Creating metadata...")
        metadata = {
            "vendor_name": invoice_data.vendor_name or "Unknown",
            "invoice_number": invoice_data.invoice_number or "Unknown",
            "invoice_date": str(invoice_data.invoice_date) if invoice_data.invoice_date else "Unknown",
            "total_amount": str(invoice_data.total_amount) if invoice_data.total_amount else "0",
            "currency": invoice_data.currency or "USD",
            "line_item_count": len(invoice_data.line_items) if invoice_data.line_items else 0,
        }
        logger.info("Metadata created")
        
        # Store in ChromaDB
        logger.info("Adding document to ChromaDB collection (this will generate embeddings)...")
        try:
            self.collection.add(
                documents=[document_text],
                metadatas=[metadata],
                ids=[invoice_id]
            )
            logger.info(f"✅ Successfully stored invoice {invoice_id} in ChromaDB")
        except Exception as e:
            logger.error(f"❌ Error adding to ChromaDB collection: {e}")
            raise
        
        return invoice_id
    
    def store_in_postgres(self, invoice_data: InvoiceData) -> Optional[int]:
        """
        Store invoice data in PostgreSQL database.
        
        Args:
            invoice_data: Structured invoice data to store
            
        Returns:
            PostgreSQL invoice ID if successful, None otherwise
        """
        try:
            session = get_session()
            
            # Create Invoice record
            invoice = Invoice(
                invoice_number=invoice_data.invoice_number,
                vendor_name=invoice_data.vendor_name,
                invoice_date=invoice_data.invoice_date,
                due_date=invoice_data.due_date,
                subtotal=invoice_data.subtotal,
                tax_amount=invoice_data.tax_amount,
                total_amount=invoice_data.total_amount,
                currency=invoice_data.currency or 'USD'
            )
            
            # Add line items
            for item in invoice_data.line_items:
                line_item = LineItem(
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    amount=item.amount
                )
                invoice.line_items.append(line_item)
            
            # Commit to database
            session.add(invoice)
            session.commit()
            invoice_id = invoice.id
            session.close()
            
            logger.info(f"Successfully stored invoice in PostgreSQL with ID: {invoice_id}")
            return invoice_id
            
        except Exception as e:
            logger.error(f"Error storing invoice in PostgreSQL: {e}")
            if session:
                session.rollback()
                session.close()
            return None
    
    def answer_question(self, question: str, n_results: int = 3):
        """
        Answer a natural language question about invoices using RAG.
        
        Args:
            question: Natural language question
            n_results: Number of invoices to use as context
        
        Returns:
            Tuple of (answer_string, context_dict)
        """
        # Query ChromaDB for relevant invoices
        context = self.collection.query(
            query_texts=[question],
            n_results=n_results
        )
        
        if not context['ids'] or len(context['ids'][0]) == 0:
            return "I couldn't find any relevant invoices to answer your question.", context
        
        # Build context string
        context_parts = []
        for i in range(len(context['ids'][0])):
            meta = context['metadatas'][0][i]
            context_parts.append(f"Invoice {i+1}:")
            context_parts.append(f"  Vendor: {meta.get('vendor_name', 'Unknown')}")
            context_parts.append(f"  Number: {meta.get('invoice_number', 'Unknown')}")
            context_parts.append(f"  Total: {meta.get('total_amount', 'Unknown')} {meta.get('currency', 'USD')}")
            context_parts.append("")
        
        context_str = "\n".join(context_parts)
        
        # Generate answer with LangChain
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", "You are a helpful financial assistant. Answer concisely based on the invoice data provided."),
                ("user", "Invoice data:\n{context}\n\nQuestion: {question}\n\nAnswer:")
            ])
            chain = prompt | self.llm
            response = chain.invoke({"context": context_str, "question": question})
            return response.content, context
        except Exception as e:
            return f"Error: {str(e)}", context
    
    def search(self, query: str, n_results: int = 5):
        """Search invoices - returns ChromaDB query format."""
        return self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
    
    def get_stats(self):
        """Get database statistics."""
        count = self.collection.count()
        return {
            'total_invoices': count,
            'collection_name': self.collection.name,
            'database_path': settings.chroma_persist_directory
        }
    
    def _create_document_text(self, invoice_data: InvoiceData) -> str:
        """Create searchable text from invoice data."""
        parts = [
            f"Vendor: {invoice_data.vendor_name}" if invoice_data.vendor_name else "",
            f"Invoice Number: {invoice_data.invoice_number}" if invoice_data.invoice_number else "",
            f"Date: {invoice_data.invoice_date}" if invoice_data.invoice_date else "",
            f"Total: {invoice_data.total_amount} {invoice_data.currency}" if invoice_data.total_amount else "",
        ]
        
        if invoice_data.line_items:
            parts.append("Items:")
            for item in invoice_data.line_items:
                if item.description:
                    parts.append(f"- {item.description} ${item.amount}" if item.amount else f"- {item.description}")
        
        return "\n".join(filter(None, parts))
