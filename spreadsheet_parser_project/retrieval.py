from google import genai
from google.cloud import bigquery
ai_client = genai.Client(vertexai=True, project="rugged-coil-514202-s2", location="global")

sql_search = """
SELECT 
  base.Transaction_ID,
  base.Date,
  base.Customer_ID,
  base.Units,
  base.Unit_Price_USD,
  base.Total_Amount_USD,
  base.Status,
  base.Department,
  base.Region,
  base.Product_SKU,
  distance
FROM VECTOR_SEARCH(
  TABLE `rugged-coil-514202-s2.vector_test.master_file`, 
  'Vector',
    (SELECT embedding
      FROM AI.GENERATE_EMBEDDING(
        MODEL `rugged-coil-514202-s2.vector_test.gemini_embedding_model`,
        (SELECT @user_question AS content),
        STRUCT(768 AS output_dimensionality)
      )
    ),
  top_k => @top_k,
  distance_type => 'COSINE'
)  
"""

def row_retrieval(user_question: str, top_k: int, bigquery_client = bigquery.Client(project="rugged-coil-514202-s2", location="us-east4")):
    query_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("user_question", "STRING", user_question),
            bigquery.ScalarQueryParameter("top_k", "INT64", top_k)
        ]
    )
    query_job = bigquery_client.query(sql_search, job_config=query_config)
    results = query_job.result()
    rows = [
        {
            "Transaction_ID": row.Transaction_ID,
            "Date": row.Date,
            "Customer_ID": row.Customer_ID,
            "Units": row.Units,
            "Unit_Price_USD": row.Unit_Price_USD,
            "Total_Amount_USD": row.Total_Amount_USD,
            "Distance": row.distance,
            "Status": row.Status,
            "Department": row.Department,
            "Region": row.Region,
            "Product_SKU": row.Product_SKU
        }
        for row in results
    ]
    return rows

def format_context(rows):
    context = ""
    if not rows:
        return "No relevant data found."
    for row in rows:
        context += (", ").join(f"Transaction ID: {row['Transaction_ID']}, " 
        f"Date: {row['Date']}, " 
        f"Customer ID: {row['Customer_ID']}, " 
        f"Units: {row['Units']}, "
        f"Unit Price (USD): {row['Unit_Price_USD']}, "
        f"Total Amount (USD): {row['Total_Amount_USD']}, "
        f"Status: {row['Status']}, "
        f"Department: {row['Department']}, "
        f"Region: {row['Region']}, "
        f"Product SKU: {row['Product_SKU']}, \n")
    return context

def response(user_question: str, context: str):
    response = ai_client.models.generate_content(
        model="gemini-3.8-flash", #Cheapest model plus fastest model, good for search and retrieval.
        contents=f"""You are a data retrieval assistant. You can answer small questions regarding organization and specific details about a row of data, but you can not answer full
        detailed questions involving how it affects the company. Context: {context}\n\nUser Question: {user_question}\n\nAnswer:"""
    )
    return response.text

def question(user_question: str, top_k: int):
    rows = row_retrieval(user_question, top_k)
    context = format_context(rows)
    answer = response(user_question, context)
    return {"answer": answer, "matches": rows}

if __name__ == "__main__":
  sample_q = "Show me transactions with high total amounts (greatest to least) and their customer IDs and the department either being cloud_billing or customer_success. If there are missing values, skip them."
  out = question(sample_q, top_k=1000)
  print("ANSWER:\n", out["answer"])
  #print("\nMATCHED ROWS:\n", out["matches"])