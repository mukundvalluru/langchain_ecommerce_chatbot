"""SQL Database Toolkit for querying the e-commerce database."""

from pathlib import Path
from typing import List

from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_openai import ChatOpenAI


def get_db_path() -> Path:
    """Return the path to the ecommerce database."""
    return Path(__file__).resolve().parents[2] / "ecommerce.db"


def get_database() -> SQLDatabase:
    """Create and return a SQLDatabase connection to ecommerce.db."""
    db_path = get_db_path()
    db_uri = f"sqlite:///{db_path}"
    return SQLDatabase.from_uri(db_uri)


def get_sql_toolkit_tools() -> List:
    """
    Return SQL database tools from SQLDatabaseToolkit.
    
    The toolkit provides these tools:
    - sql_db_list_tables: List all tables in the database
    - sql_db_schema: Get schema for specific tables
    - sql_db_query: Execute SQL queries
    - sql_db_query_checker: Validate SQL before execution
    """
    db = get_database()
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    return toolkit.get_tools()


def get_sql_tools() -> List:
    """Alias for get_sql_toolkit_tools()."""
    return get_sql_toolkit_tools()


__all__ = ["get_sql_tools", "get_sql_toolkit_tools", "get_database"]