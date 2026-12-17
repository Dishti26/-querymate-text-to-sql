
from database import (
    upload_file_to_database,
    get_database_schema,
    execute_sql_query
)

from ai_engine import generate_sql, generate_explanation

import streamlit as st
import plotly.express as px


# Page configuration
st.set_page_config(
    page_title="QueryMate | AI SQL Assistant",
    page_icon="🤖",
    layout="wide"
)


# Application heading
st.title("🤖 QueryMate")
st.subheader("Ask questions about your data. Get SQL-powered answers.")

st.markdown(
    """
    Upload your Excel or CSV file and ask questions in plain English.
    QueryMate will generate SQL, retrieve answers, and explain the results.
    """
)

st.divider()


# File upload section
st.header("📁 Upload Your Dataset")

uploaded_file = st.file_uploader(
    "Choose an Excel or CSV file",
    type=["xlsx", "xls", "csv"]
)


# Handle uploaded file
if uploaded_file is not None:
    try:
        df = upload_file_to_database(uploaded_file)

        st.success("Dataset uploaded successfully!")

        st.subheader("📋 Dataset Preview")
        st.dataframe(df.head(10), use_container_width=True)

        st.write(f"Total Rows: {df.shape[0]}")
        st.write(f"Total Columns: {df.shape[1]}")

    except Exception as e:
        st.error(f"Error uploading file: {e}")


st.divider()


# Question section
st.header("💬 Ask Your Data")

question = st.text_area(
    "Enter your question in plain English",
    placeholder="Example: Show me the top 5 campaigns by total spend"
)

ask_button = st.button(
    "✨ Generate Answer",
    type="primary"
)


# Generate SQL, execute query, visualize and explain results
if ask_button:

    if uploaded_file is None:
        st.warning("Please upload an Excel or CSV file first.")

    elif not question.strip():
        st.warning("Please enter a question about your data.")

    else:
        try:
            # Generate SQL
            with st.spinner("🤖 AI is generating your SQL query..."):

                schema = get_database_schema()
                sql_query = generate_sql(question, schema)

            st.subheader("📝 Generated SQL")
            st.code(sql_query, language="sql")


            # Execute SQL
            with st.spinner("Executing SQL query..."):

                results = execute_sql_query(sql_query)

            st.subheader("📊 Query Results")
            st.dataframe(results, use_container_width=True)

            st.success("Query executed successfully!")


            # Automatic Chart Generation
            st.subheader("📈 Data Visualization")

            if not results.empty:

                numeric_columns = results.select_dtypes(
                    include="number"
                ).columns.tolist()

                categorical_columns = results.select_dtypes(
                    exclude="number"
                ).columns.tolist()

                if numeric_columns and categorical_columns:

                    x_column = categorical_columns[0]
                    y_column = numeric_columns[0]

                    if any(
                        word in x_column.lower()
                        for word in ["date", "month", "year"]
                    ):

                        fig = px.line(
                            results,
                            x=x_column,
                            y=y_column,
                            markers=True,
                            title=f"{y_column} over {x_column}"
                        )

                    else:

                        fig = px.bar(
                            results,
                            x=x_column,
                            y=y_column,
                            title=f"{y_column} by {x_column}",
                            text_auto=True
                        )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                elif numeric_columns and len(results) == 1:

                    st.metric(
                        label=numeric_columns[0],
                        value=f"{results[numeric_columns[0]].iloc[0]:,.2f}"
                    )

                else:

                    st.info(
                        "No suitable numeric and categorical columns "
                        "were found to generate a chart."
                    )

            else:

                st.info("No results available to visualize.")


            # AI Explanation
            with st.spinner("🤖 AI is explaining your results..."):

                explanation = generate_explanation(
                    question,
                    sql_query,
                    results
                )

            st.subheader("💡 AI Explanation")
            st.write(explanation)


        except Exception as e:

            st.error(f"Something went wrong: {e}")
