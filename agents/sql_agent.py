"""
Text-to-SQL Agent

Converts natural language questions to SQL queries and executes them
against the PostgreSQL database containing invoice data.
"""

from langchain_community.utilities import SQLDatabase
from langchain_groq import ChatGroq
from langchain_community.agent_toolkits import create_sql_agent
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


class TextToSQLAgent:
    """
    Agent for querying invoice database using natural language.
    
    Converts questions like "Show all invoices from SuperStore" into
    SQL queries and executes them against PostgreSQL.
    """
    
    def __init__(self):
        """Initialize the text-to-SQL agent."""
        try:
            # Connect to PostgreSQL
            self.db = SQLDatabase.from_uri(
                settings.database_url,
                include_tables=['invoices', 'line_items']
            )
            
            # Initialize LLM with timeout
            self.llm = ChatGroq(
                api_key=settings.groq_api_key,
                model=settings.groq_model,
                temperature=0,  # Deterministic for SQL generation
                timeout=60,  # 60 second timeout for API calls
                max_retries=2
            )
            
            # Create SQL toolkit
            toolkit = SQLDatabaseToolkit(db=self.db, llm=self.llm)
            
            # Create SQL agent with limits
            self.agent = create_sql_agent(
                llm=self.llm,
                toolkit=toolkit,
                verbose=True,
                agent_type="openai-tools",
                handle_parsing_errors=True,
                max_iterations=15,  # Limit iterations to prevent hanging
                max_execution_time=60  # 60 second max execution
            )
            
            logger.info("Text-to-SQL agent initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Text-to-SQL agent: {e}")
            raise
    
    def query(self, question: str) -> dict:
        """
        Convert natural language question to SQL and execute.
        
        Args:
            question: Natural language question about invoices
        
        Returns:
            Dict with success status, answer, and optional SQL query
        
        Examples:
            - "Show all invoices from SuperStore"
            - "What is the total amount of all invoices?"
            - "List invoices over $1000"
            - "Which vendor has the most invoices?"
        """
        try:
            # Execute query through agent with timeout
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("SQL query execution timed out after 60 seconds")
            
            # Set alarm for 60 seconds (only works on Unix-like systems)
            # For Windows, we'll rely on the HTTP timeout
            result = self.agent.invoke({"input": question})
            
            return {
                "success": True,
                "answer": result.get('output', 'No result'),
                "question": question
            }
            
        except TimeoutError as e:
            logger.error(f"SQL query timed out: {e}")
            return {
                "success": False,
                "answer": "Query timed out. Please try a simpler question.",
                "question": question
            }
        except Exception as e:
            logger.error(f"Error executing SQL query: {e}")
            return {
                "success": False,
                "answer": f"Error: {str(e)}",
                "question": question
            }
