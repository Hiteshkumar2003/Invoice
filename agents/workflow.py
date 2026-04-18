"""
LangGraph Workflow for Invoice Processing Pipeline

Orchestrates the 3 agents in a state machine:
1. Extractor -> 2. Validator -> 3. RAG Storage
"""

from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from agents import InvoiceExtractor, InvoiceValidator, InvoiceRAGAgent
from models.invoice import InvoiceData


class InvoiceState(TypedDict):
    """State passed between agents."""
    invoice_path: str
    extracted_data: Optional[InvoiceData]
    validation_result: Optional[dict]
    invoice_id: Optional[str]
    error: Optional[str]
    store: bool


def extract_node(state: InvoiceState) -> InvoiceState:
    """Agent 1: Extract invoice data."""
    extractor = InvoiceExtractor()
    result = extractor.extract_from_image(state["invoice_path"])
    
    if result.success:
        state["extracted_data"] = result.data
    else:
        state["error"] = result.error_message
    return state


def validate_node(state: InvoiceState) -> InvoiceState:
    """Agent 2: Validate invoice data."""
    if state.get("error") or not state.get("extracted_data"):
        return state
    
    validator = InvoiceValidator()
    validation = validator.validate(state["extracted_data"])
    state["validation_result"] = {
        "is_valid": validation.is_valid,
        "confidence_score": validation.confidence_score,
        "summary": validation.summary,
        "error_count": validation.error_count
    }
    return state


def storage_node(state: InvoiceState) -> InvoiceState:
    """Agent 3: Store in RAG database."""
    if state.get("error") or not state.get("extracted_data") or not state.get("store", True):
        return state
    
    rag_agent = InvoiceRAGAgent()
    invoice_id = rag_agent.store_invoice(state["extracted_data"])
    state["invoice_id"] = invoice_id
    return state


def should_continue(state: InvoiceState) -> str:
    """Routing logic."""
    if state.get("error"):
        return END
    if not state.get("extracted_data"):
        return END
    return "validate"


# Build the graph
def create_invoice_workflow():
    """Create the LangGraph workflow."""
    workflow = StateGraph(InvoiceState)
    
    # Add nodes
    workflow.add_node("extract", extract_node)
    workflow.add_node("validate", validate_node)
    workflow.add_node("storage", storage_node)
    
    # Add edges
    workflow.set_entry_point("extract")
    workflow.add_conditional_edges(
        "extract",
        should_continue,
        {"validate": "validate", END: END}
    )
    workflow.add_edge("validate", "storage")
    workflow.add_edge("storage", END)
    
    return workflow.compile()

