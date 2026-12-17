
import os
import re
import sqlite3
import pandas as pd

from sqlalchemy import create_engine, inspect


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DB_PATH = os.path.join("data", "querymate.db")
TABLE_NAME = "uploaded_data"


def get_engine():
    """Create and return a SQLite database engine."""

    os.makedirs("data", exist_ok=True)

    return create_engine(f"sqlite:///{DB_PATH}")


# --------------------------------------------------
# UPLOAD EXCEL OR CSV FILE
# --------------------------------------------------

def upload_file_to_database(uploaded_file):
    """Read an uploaded Excel or CSV file and save it to SQLite."""

    file_name = uploaded_file.name.lower()

    try:
        uploaded_file.seek(0)

        if file_name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)

        elif file_name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file)

        else:
            raise ValueError(
                "Unsupported file format. Upload CSV or Excel."
            )

    except Exception as e:
        raise ValueError(f"Could not read uploaded file: {e}")

    if df.empty:
        raise ValueError("The uploaded file contains no data.")

    # Clean column names
    df.columns = [str(column).strip() for column in df.columns]

    if df.columns.duplicated().any():
        raise ValueError(
            "Duplicate column names found. Please rename them."
        )

    engine = get_engine()

    try:
        # Replace the previous dataset
        df.to_sql(
            TABLE_NAME,
            engine,
            if_exists="replace",
            index=False
        )

    except Exception as e:
        raise RuntimeError(
            f"Could not save dataset to database: {e}"
        )

    finally:
        engine.dispose()

    return df


# --------------------------------------------------
# GET DATABASE SCHEMA
# --------------------------------------------------

def get_database_schema():
    """Retrieve table names, columns and data types."""

    engine = get_engine()

    try:
        inspector = inspect(engine)
        schema = {}

        for table_name in inspector.get_table_names():

            columns = inspector.get_columns(table_name)

            schema[table_name] = [
                {
                    "column": column["name"],
                    "type": str(column["type"])
                }
                for column in columns
            ]

        if not schema:
            raise ValueError(
                "No dataset found. Please upload a file first."
            )

        return schema

    finally:
        engine.dispose()


# --------------------------------------------------
# VALIDATE SQL QUERY
# --------------------------------------------------

def validate_sql_query(sql_query):
    """Allow one read-only SELECT query."""

    if not isinstance(sql_query, str) or not sql_query.strip():
        raise ValueError("SQL query cannot be empty.")

    query = sql_query.strip()

    # Remove optional Markdown SQL fences
    query = re.sub(
        r"^```(?:sql)?\s*|\s*```$",
        "",
        query,
        flags=re.IGNORECASE
    ).strip()

    # Remove one optional trailing semicolon
    if query.endswith(";"):
        query = query[:-1].strip()

    # Reject multiple statements
    if ";" in query:
        raise ValueError(
            "Multiple SQL statements are not allowed."
        )

    # Only SELECT queries are accepted
    if not re.match(r"^SELECT\b", query, re.IGNORECASE):
        raise ValueError(
            "Only SELECT queries are allowed."
        )

    # Reject SQL comments
    if "--" in query or "/*" in query or "*/" in query:
        raise ValueError(
            "SQL comments are not allowed."
        )

    return query


# --------------------------------------------------
# EXECUTE READ-ONLY SQL QUERY
# --------------------------------------------------

def execute_sql_query(sql_query):
    """Execute a validated, read-only SQL query."""

    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            "Database not found. Please upload a file first."
        )

    query = validate_sql_query(sql_query)

    database_uri = (
        f"file:{os.path.abspath(DB_PATH)}?mode=ro"
    )

    connection = sqlite3.connect(
        database_uri,
        uri=True
    )

    try:
        connection.execute("PRAGMA query_only = ON")

        # SQLite authorizer: permit reads and safe SELECT functions only
        def authorize(action, arg1, arg2, database, trigger):
            if action in (
                sqlite3.SQLITE_SELECT,
                sqlite3.SQLITE_READ,
                sqlite3.SQLITE_FUNCTION
            ):
                return sqlite3.SQLITE_OK

            return sqlite3.SQLITE_DENY

        connection.set_authorizer(authorize)

        cursor = connection.execute(query)

        if cursor.description is None:
            raise ValueError(
                "The query did not return a result table."
            )

        columns = [item[0] for item in cursor.description]

        rows = cursor.fetchmany(1000)

        results = pd.DataFrame(rows, columns=columns)

        return results

    except sqlite3.Error as e:
        raise RuntimeError(
            f"SQL execution failed: {e}"
        )

    finally:
        connection.close()
