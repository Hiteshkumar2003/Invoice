"""
SQLAlchemy Database Models for PostgreSQL Storage

This module defines the database schema for storing invoice data
in PostgreSQL using SQLAlchemy ORM.
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
from config.settings import settings

Base = declarative_base()


class Invoice(Base):
    """Invoice table for storing invoice header data."""
    
    __tablename__ = 'invoices'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_number = Column(String(100), unique=True, nullable=False)
    vendor_name = Column(String(200))
    invoice_date = Column(Date)
    due_date = Column(Date)
    subtotal = Column(Float)
    tax_amount = Column(Float)
    total_amount = Column(Float)
    currency = Column(String(10), default='USD')
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to line items
    line_items = relationship("LineItem", back_populates="invoice", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Invoice(id={self.id}, invoice_number='{self.invoice_number}', vendor='{self.vendor_name}')>"


class LineItem(Base):
    """Line items table for storing individual invoice line items."""
    
    __tablename__ = 'line_items'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(Integer, ForeignKey('invoices.id', ondelete='CASCADE'), nullable=False)
    description = Column(String(500))
    quantity = Column(Float)
    unit_price = Column(Float)
    amount = Column(Float)
    
    # Relationship to invoice
    invoice = relationship("Invoice", back_populates="line_items")
    
    def __repr__(self):
        return f"<LineItem(id={self.id}, description='{self.description}', amount={self.amount})>"


# Database engine and session factory
def get_engine():
    """Create and return SQLAlchemy engine."""
    return create_engine(
        settings.database_url,
        echo=False,  # Set to True for SQL query logging
        pool_pre_ping=True  # Verify connections before using
    )


def init_database():
    """Initialize database tables."""
    engine = get_engine()
    Base.metadata.create_all(engine)
    return engine


def get_session():
    """Get a new database session."""
    engine = get_engine()
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return SessionLocal()


# Initialize database on module import
try:
    init_database()
    print("✅ PostgreSQL database initialized successfully")
except Exception as e:
    print(f"⚠️ Warning: Could not initialize PostgreSQL database: {e}")
    print("   Make sure PostgreSQL is running and DATABASE_URL is correct in .env")
