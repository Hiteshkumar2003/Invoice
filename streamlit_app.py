"""
Streamlit Frontend for Invoice Processing Pipeline

This provides an interactive web interface using Streamlit that connects
to the FastAPI backend for invoice processing, validation, and querying.

Run with: streamlit run streamlit_app.py
Make sure the FastAPI server is running: uvicorn main:app --reload
"""

import streamlit as st
import requests
import json
from pathlib import Path
from typing import Optional, Dict, Any
import time
import os

# API Configuration (supports Docker environment variable)
API_URL = os.getenv("API_URL", "http://localhost:8000")

# Page Configuration
st.set_page_config(
    page_title="Invoice and Document Processing System",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #667eea;
        text-align: center;
        padding: 1rem;
        font-weight: bold;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
    }
    .stat-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 0.5rem;
        color: white;
        text-align: center;
        overflow: hidden;
    }
    .stat-number {
        font-size: 2.5rem;
        font-weight: bold;
        word-wrap: break-word;
        overflow-wrap: break-word;
        hyphens: auto;
    }
    .stat-label {
        font-size: 1rem;
        opacity: 0.9;
    }
</style>
""", unsafe_allow_html=True)


def check_api_health() -> bool:
    """Check if the API server is running."""
    try:
        response = requests.get(f"{API_URL}/", timeout=2)
        return response.status_code == 200
    except:
        return False


def upload_invoice(file_bytes, filename: str, store: bool = True) -> Optional[Dict[str, Any]]:
    """Upload and process an invoice."""
    try:
        files = {'file': (filename, file_bytes, 'application/octet-stream')}
        params = {'store': store}
        response = requests.post(f"{API_URL}/upload", files=files, params=params, timeout=300)
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Upload failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error uploading invoice: {str(e)}")
        return None


def search_invoices(query: str, n_results: int = 5) -> Optional[Dict[str, Any]]:
    """Search for invoices using semantic search."""
    try:
        payload = {"query": query, "n_results": n_results}
        response = requests.post(f"{API_URL}/search", json=payload, timeout=30)
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Search failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error searching invoices: {str(e)}")
        return None


def ask_question(question: str, n_context: int = 3) -> Optional[Dict[str, Any]]:
    """Ask a natural language question about invoices (RAG-based)."""
    try:
        payload = {"question": question, "n_context": n_context}
        response = requests.post(f"{API_URL}/ask", json=payload, timeout=30)
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Question failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error asking question: {str(e)}")
        return None


def ask_sql_question(question: str) -> Optional[Dict[str, Any]]:
    """Ask a natural language question using SQL."""
    try:
        payload = {"question": question}
        response = requests.post(f"{API_URL}/sql-query", json=payload, timeout=120)
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"SQL query failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error executing SQL query: {str(e)}")
        return None


def get_stats() -> Optional[Dict[str, Any]]:
    """Get database statistics."""
    try:
        response = requests.get(f"{API_URL}/stats", timeout=10)
        
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except Exception as e:
        return None


def display_invoice_data(data: Dict[str, Any]):
    """Display extracted invoice data in a formatted way."""
    if not data:
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Invoice Details")
        st.write(f"**Vendor:** {data.get('vendor_name', 'N/A')}")
        st.write(f"**Invoice #:** {data.get('invoice_number', 'N/A')}")
        st.write(f"**Date:** {data.get('invoice_date', 'N/A')}")
        st.write(f"**Due Date:** {data.get('due_date', 'N/A')}")
    
    with col2:
        st.markdown("### Amounts")
        currency = data.get('currency') or 'USD'
        st.write(f"**Subtotal:** ${data.get('subtotal', 0)} {currency}")
        st.write(f"**Tax:** ${data.get('tax_amount', 0)} {currency}")
        st.write(f"**Total:** ${data.get('total_amount', 0)} {currency}")
    
    if data.get('line_items'):
        st.markdown("### Line Items")
        for i, item in enumerate(data['line_items'], 1):
            with st.expander(f"Item {i}: {item.get('description', 'N/A')}"):
                col1, col2, col3 = st.columns(3)
                col1.metric("Quantity", item.get('quantity', 'N/A'))
                col2.metric("Unit Price", f"${item.get('unit_price', 0)}")
                col3.metric("Amount", f"${item.get('amount', 0)}")


def display_validation(validation: Dict[str, Any]):
    """Display validation results."""
    if not validation:
        return
    
    # Overall status
    if validation['is_valid']:
        st.markdown('<div class="success-box">✅ <strong>Validation Passed</strong></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="error-box">❌ <strong>Validation Failed</strong></div>', unsafe_allow_html=True)
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Confidence", f"{validation['confidence_score']*100:.1f}%")
    col2.metric("Errors", validation['error_count'])
    col3.metric("Warnings", validation['warning_count'])
    col4.metric("Info", validation['info_count'])
    
    # Summary
    st.info(f"**Summary:** {validation['summary']}")
    
    # Issues
    if validation['issues']:
        st.markdown("#### Issues Found:")
        for issue in validation['issues']:
            severity = issue['severity'].upper()
            icon = "🔴" if severity == "ERROR" else "🟡" if severity == "WARNING" else "🔵"
            st.write(f"{icon} **[{severity}]** {issue['field']}: {issue['message']}")


# Main App
def main():
    # Header
    st.markdown('<h1 class="main-header">📄 Invoice Processing Pipeline</h1>', unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>Multi-Agent System: OCR + Validation + RAG</p>", unsafe_allow_html=True)
    
    # Check API health
    if not check_api_health():
        st.error("⚠️ **API Server Not Running!**")
        st.info("Please start the FastAPI server with: `uvicorn main:app --reload`")
        st.stop()
    
    st.success("✅ API Server is running")
    
    # Sidebar
    with st.sidebar:
        st.markdown("## Navigation")
        page = st.radio(
            "Choose a page:",
            ["Upload Invoice", "Search Invoices", "Ask Questions", "Statistics"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.markdown("## Settings")
        st.markdown("**API Endpoint:**")
        st.code(API_URL)
        
        # Get and display stats in sidebar
        stats = get_stats()
        if stats:
            st.markdown("---")
            st.markdown("## Quick Stats")
            st.metric("Total Invoices", stats['total_invoices'])
    
    # Page Content
    st.markdown("---")
    
    if page == "Upload Invoice":
        st.markdown("## Upload and Process Invoice")
        st.markdown("Upload an invoice (PDF, PNG, JPG) to extract and validate data.")
        
        uploaded_file = st.file_uploader(
            "Choose an invoice file",
            type=['pdf', 'png', 'jpg', 'jpeg'],
            help="Supported formats: PDF, PNG, JPG"
        )
        
        col1, col2 = st.columns([1, 4])
        with col1:
            store_in_db = st.checkbox("Store in database", value=True)
        
        if uploaded_file is not None:
            st.info(f"Selected file: **{uploaded_file.name}**")
            
            if st.button("Process Invoice", type="primary"):
                with st.spinner("Processing invoice... This may take a few seconds..."):
                    result = upload_invoice(uploaded_file.getvalue(), uploaded_file.name, store_in_db)
                
                if result and result['success']:
                    st.balloons()
                    st.success(f"{result['message']}")
                    
                    if result.get('invoice_id'):
                        st.code(f"Invoice ID: {result['invoice_id']}")
                    
                    # Display extraction results
                    extraction = result.get('extraction', {})
                    if extraction.get('success'):
                        st.markdown("### Extracted Data")
                        invoice_data = extraction.get('invoice_data')
                        if invoice_data:
                            display_invoice_data(invoice_data)
                        
                        # Display validation
                        st.markdown("---")
                        st.markdown("### ✔️ Validation Results")
                        validation = extraction.get('validation')
                        if validation:
                            display_validation(validation)
                        
                        # Show raw JSON
                        with st.expander("View Full Response (JSON)"):
                            st.json(result)
                    else:
                        st.error("Extraction failed!")
                        if extraction.get('error_message'):
                            st.error(extraction['error_message'])
    
    elif page == "Search Invoices":
        st.markdown("## Semantic Search")
        st.markdown("Search for invoices using natural language queries.")
        
        col1, col2 = st.columns([4, 1])
        with col1:
            search_query = st.text_input(
                "Search query",
                placeholder="e.g., 'invoices from SuperStore' or 'invoices over $500'",
                label_visibility="collapsed"
            )
        with col2:
            n_results = st.number_input("Results", min_value=1, max_value=20, value=5)
        
        # Example queries
        st.markdown("**Example queries:**")
        example_col1, example_col2, example_col3 = st.columns(3)
        with example_col1:
            if st.button("SuperStore invoices"):
                search_query = "invoices from SuperStore"
        with example_col2:
            if st.button("Invoices over $500"):
                search_query = "invoices over $500"
        with example_col3:
            if st.button("Recent invoices"):
                search_query = "recent invoices"
        
        if st.button("🔍 Search", type="primary") and search_query:
            with st.spinner("Searching..."):
                results = search_invoices(search_query, n_results)
            
            if results and results['success']:
                st.success(f"Found {results['count']} results")
                
                for i, result in enumerate(results['results'], 1):
                    metadata = result['metadata']
                    similarity = (1 - result['distance']) * 100
                    
                    with st.expander(f"📄 Result {i}: {metadata.get('vendor_name', 'N/A')} - Invoice #{metadata.get('invoice_number', 'N/A')} (Similarity: {similarity:.1f}%)"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Invoice ID:** {result['invoice_id']}")
                            st.write(f"**Vendor:** {metadata.get('vendor_name', 'N/A')}")
                            st.write(f"**Invoice #:** {metadata.get('invoice_number', 'N/A')}")
                        with col2:
                            st.write(f"**Date:** {metadata.get('invoice_date', 'N/A')}")
                            st.write(f"**Total:** ${metadata.get('total_amount', 'N/A')} {metadata.get('currency', 'USD')}")
                            st.write(f"**Line Items:** {metadata.get('line_item_count', 0)}")
                        
                        st.markdown("**Document Preview:**")
                        st.text(result['document'][:300] + "...")
    
    elif page == "Ask Questions":
        st.markdown("## Ask Questions")
        st.markdown("Ask natural language questions about your invoices using RAG or SQL.")
        
        # Query method selector
        query_method = st.radio(
            "Query Method:",
            ["RAG (Semantic Search)", "SQL (Structured Query)"],
            horizontal=True,
            help="RAG: Best for fuzzy/semantic questions. SQL: Best for exact queries and aggregations."
        )
        
        col1, col2 = st.columns([4, 1])
        with col1:
            question = st.text_input(
                "Your question",
                placeholder="e.g., 'What is my total spending?' or 'Which vendor has the most invoices?'",
                label_visibility="collapsed"
            )
        
        if query_method == "RAG (Semantic Search)":
            with col2:
                n_context = st.number_input("Context", min_value=1, max_value=10, value=3)
        
        # Example questions
        st.markdown("**Example questions:**")
        example_col1, example_col2, example_col3 = st.columns(3)
        with example_col1:
            if st.button("Total spending"):
                question = "What is the total amount of all invoices?"
        with example_col2:
            if st.button("Highest invoice"):
                question = "Which vendor has the highest invoice?"
        with example_col3:
            if st.button("Most invoices"):
                question = "Which vendor has the most invoices?"
        
        if st.button("Ask", type="primary") and question:
            with st.spinner("Thinking..."):
                if query_method == "SQL (Structured Query)":
                    result = ask_sql_question(question)
                else:
                    result = ask_question(question, n_context)
            
            if result and result.get('success'):
                st.markdown('<div class="success-box">', unsafe_allow_html=True)
                st.markdown(f"### Answer:\n{result['answer']}")
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Show query method used
                st.caption(f"Query method: {query_method}")
                
                # Show context for RAG queries
                if query_method == "RAG (Semantic Search)" and result.get('context_invoices'):
                    st.markdown("---")
                    st.markdown("### Context Used:")
                    for i, ctx in enumerate(result['context_invoices'], 1):
                        metadata = ctx['metadata']
                        relevance = ctx['relevance'] * 100
                        st.write(f"{i}. **{metadata.get('vendor_name', 'N/A')}** - Invoice #{metadata.get('invoice_number', 'N/A')} (Relevance: {relevance:.1f}%)")
    
    elif page == "Statistics":
        st.markdown("## Database Statistics")
        
        if st.button("Refresh Stats"):
            st.rerun()
        
        stats = get_stats()
        
        if stats:
            # Display stats in cards
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-number">{stats['total_invoices']}</div>
                    <div class="stat-label">Total Invoices</div>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-number">{stats['collection_name']}</div>
                    <div class="stat-label">Collection Name</div>
                </div>
                """, unsafe_allow_html=True)
            
            with col3:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-number">ChromaDB</div>
                    <div class="stat-label">Vector Database</div>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("---")
            
            # Database info
            st.markdown("### Database Information")
            st.info(f"**Database Path:** {stats['database_path']}")
            
            # Full stats JSON
            with st.expander("🔍 View Full Statistics (JSON)"):
                st.json(stats)
        else:
            st.error("Failed to fetch statistics")


if __name__ == "__main__":
    main()
