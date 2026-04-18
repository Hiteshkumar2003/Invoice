"""
Configuration management for the application.

This module handles all environment variables and application settings.
It uses pydantic-settings for type-safe configuration with automatic
validation and clear error messages if required settings are missing.

Security note: API keys are loaded from environment variables, never
hardcoded in source code. The .env file containing secrets must never
be committed to version control.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Pydantic automatically:
    - Loads values from .env file
    - Validates types
    - Provides clear error messages for missing required fields
    - Handles type conversion (str to int, etc.)
    """
    
    # Groq API Configuration (for LLM-based text parsing)
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"
    
    # Ollama Configuration (for local LLM inference)
    ollama_model: str = "mistral"  # Options: mistral, llama2, phi3, etc.
    ollama_base_url: str = "http://localhost:11434"  # Ollama server URL
    
    # Model Parameters
    max_tokens: int = 4096
    temperature: float = 0.0  # 0.0 for deterministic extraction
    
    # Database Configuration - PostgreSQL
    database_url: str = "postgresql://postgres:postgres@localhost:5432/invoices_db"
    
    # ChromaDB Configuration (for later phases)
    chroma_persist_directory: str = "./chroma_db"
    chroma_collection_name: str = "invoice_documents"
    
    # Embedding Model (for later phases)
    embedding_model: str = "text-embedding-3-small"
    
    # Application Settings
    app_name: str = "AI Invoice Processing System"
    debug: bool = False
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,  # Allow both ANTHROPIC_API_KEY and anthropic_api_key
        extra="ignore"  # Ignore extra fields in .env
    )


# Global settings instance
# This is imported throughout the application as: from config.settings import settings
settings = Settings()


# Validation check on module import
if not settings.groq_api_key or settings.groq_api_key == "your_groq_api_key_here":
    raise ValueError(
        "GROQ_API_KEY not configured. "
        "Please copy .env.example to .env and add your Groq API key from https://console.groq.com/"
    )
