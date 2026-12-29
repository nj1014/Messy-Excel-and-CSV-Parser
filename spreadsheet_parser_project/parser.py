#These are my goals with this project:
#
#Parses multiple files without any error
#Creates and validates schema and omits empty columns
#Hashes PII
#Accessible by AI (which has safety checks and serve a specific role) using the RAG architecture
import pandas as pd
import hashlib
import re
from math import isnan
from datetime import datetime
from pydantic import BaseModel, field_validator, ConfigDict, ValidationError
from pathlib import Path
from google.cloud import bigquery
from google.cloud import storage
from google.api_core.exceptions import NotFound, PreconditionFailed
#import functions_framework

bq = bigquery.Client()
pantry = storage.Client()
quarantine = []

schema_field = [bigquery.SchemaField("Transaction_ID", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("Date", "TIMESTAMP", mode="REQUIRED"),
    bigquery.SchemaField("Customer_ID", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("Units", "INTEGER", mode="REQUIRED"),
    bigquery.SchemaField("Unit_Price_USD", "FLOAT", mode="REQUIRED"),
    bigquery.SchemaField("Total_Amount_USD", "FLOAT", mode="REQUIRED"),
    bigquery.SchemaField("Department", "STRING", mode="NULLABLE"), 
    bigquery.SchemaField("Region", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("Product_SKU", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("Status", "STRING", mode="NULLABLE"),
    #bigquery.SchemaField("Vector", "FLOAT64", mode="REPEATED") #Repeated treats this column like an array since there's no default array type.
    ]

vectorization_query = """
UPDATE `rugged-coil-514202-s2.vector_test.master_file` as mf
SET Vector = generated.embedding
FROM AI.GENERATE_EMBEDDING(
  MODEL `rugged-coil-514202-s2.vector_test.gemini_embedding_model`,(
    SELECT
      Transaction_ID,
      CONCAT(
          'Transaction ID: ', Transaction_ID,
          'Date: ', CAST(DATE AS STRING),
          'Customer ID: ', Customer_ID,
          'Units: ', CAST(Units AS STRING),
          'Price Per Unit (USD): ', CAST(Unit_Price_USD AS STRING),
          'Total Price (USD): ', CAST(Total_Amount_USD AS STRING)
        ) AS content
    FROM `rugged-coil-514202-s2.vector_test.master_file`
    
  ),
  STRUCT(768 AS output_dimensionality)
) AS generated
WHERE mf.Transaction_ID = generated.Transaction_ID;
"""

job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE", schema=schema_field)

#Make it so that 

key_words = {
        "Date" : r"date|time|created",
        "Transaction_ID" : r"order|txn|transaction",
        "Customer_ID" : r"account|acct|customer|client",
        "Status" : r"status",
        "Product_SKU" : r"sku|product",
        "Unit_Price_USD" : r"price|cost",
        "Total_Amount_USD" : r"total|amount",
        "Region" : r"region",
        "Units" : r"units|quantity|qty",
        "Department" : r"department"
    }


class GCS_Bucket_Request(BaseModel):
    bucket_path: str
    blob_path: str

class SchemaValidator(BaseModel):  
    Date : datetime
    Transaction_ID : str
    Customer_ID : str
    Status : str | None = None
    Product_SKU : str | None = None
    Unit_Price_USD : float
    Total_Amount_USD : float
    Region: str | None = None
    Units: int
    Department : str | None = None
    model_config = ConfigDict(extra='ignore')

    @field_validator('Customer_ID', 'Transaction_ID', mode='before')
    @classmethod
    def uppercase(cls, value):
        return str(value).strip().upper()

    @field_validator('Date', mode='before')
    @classmethod
    def convert_to_timestamp(cls, value):
            # 1. If already a timestamp, pass it through
            if value is None:
                return value
            try:
                if isinstance(value, datetime):
                    return pd.to_datetime(value, utc=True)
                if isinstance(value, (int, float)):
                    return pd.to_datetime(value, utc=True, origin="unix", unit="s")
                return pd.to_datetime(value, utc=True, format="mixed")
            except Exception:
                return value  # Let Pydantic catch invalid dates and send to quarantine

    @field_validator('*', mode='before')
    @classmethod
    def convert_to_none(cls, value):
            if isinstance(value, float) and isnan(value):
                return None
            if str(value) and str(value).strip().lower() in ("nan", "nat"):
                return None
            return value

def schema_matching(data):
        
        for schemName, value in key_words.items():
            col = data.columns[data.columns.str.contains(value, case=False, na=False)] #matches colums using false/true as the index
            
            if not col.empty:
                data = data.rename(columns={col[0]: schemName})

        missing_columns = key_words.keys() - set(data.columns)
        for column in missing_columns:
            data[column] = None
            if "Total_Amount_USD" in column and not "Unit_Price_USD" in missing_columns:
                data["Unit_Price_USD"] = (data["Unit_Price_USD"].astype(str).str.replace(r"[^0-9.]", "", regex=True))
                data["Unit_Price_USD"] = pd.to_numeric(data["Unit_Price_USD"], errors="coerce") #Converts the string back into a number.
                data["Units"] = (data["Units"].astype(str).str.replace(r"[^0-9.]", "", regex=True))
                data["Units"] = pd.to_numeric(data["Units"], errors="coerce")
                data["Total_Amount_USD"] = data["Unit_Price_USD"] * data["Units"]
            elif "Unit_Price_USD" in column and not "Total_Amount_USD" in missing_columns:
                data["Total_Amount_USD"] = (data["Total_Amount_USD"].astype(str).str.replace(r"[^0-9.]", "", regex=True))
                data["Total_Amount_USD"] = pd.to_numeric(data["Total_Amount_USD"], errors="coerce") #Converts the string back into a number.
                data["Units"] = (data["Units"].astype(str).str.replace(r"[^0-9.]", "", regex=True))
                data["Units"] = pd.to_numeric(data["Units"], errors="coerce")
                data["Unit_Price_USD"] = data["Total_Amount_USD"] / data["Units"]
        return data

def schema_validation(file):
    file = file.where(pd.notnull(file), None) #can use pd.notnull() even though it's an alias of pd.notna()
    valid_row = []

    for row_index, row in enumerate(file.itertuples(index=False), start=1): #Itertuples iterates over rows instead of the entire frame
        try: 
            row = row._asdict()  # Convert namedtuple to dictionary
            validated_data = SchemaValidator.model_validate(row)
            valid_row.append(validated_data)
        except ValidationError as error:
            print(error)
            print(f"Schema validation failed, moving line at {row_index} into quarantine")
            quarantine.append(row)
    if not valid_row:
        return pd.DataFrame()
    return pd.DataFrame([row.model_dump() for row in valid_row])

def sanitize_columns(file):
    file.columns = [str(col).strip() for col in file.columns]
    file.columns = [re.sub(r'[^a-zA-Z0-9_]', '', col) for col in file.columns]
    return file

def find_data_excel(file):
    with file.open('rb') as excel_bytes: #Reads it as bytes so it can be put into pd.ExcelFile() for traversing its sheets.
        xcel_file = pd.ExcelFile(excel_bytes)
        sheett = 0
        for sheet in xcel_file.sheet_names:
            if "summary" in sheet.lower() or "cover" in sheet.lower():
                sheett+=1
                continue
            x = pd.read_excel(xcel_file, sheet_name=sheett, header=None)
            if x.shape[0] > 3 and x.shape[1] > 2:
                index = x[0].first_valid_index()
                c = pd.read_excel(xcel_file, sheet_name=sheett, skiprows=index)
                return schema_validation(schema_matching(sanitize_columns(c)))
    return pd.DataFrame()

def find_delimiter(file):
    with file.open('r', encoding="utf-8") as f:
        skip = 0
        for line in f:
            line = line.strip()
            if line.startswith("#"):
                skip+=1
                continue  # Skip comment lines
            else:
                sep = max((",", ";", ":", "|"), key=line.count)
                if line.count(sep) == 0:
                    raise ValueError(f"None of the separators are found in the line: {line}")
                c = pd.read_csv(file.open("rb"), sep=sep, skiprows=skip, encoding="utf-8") #Delimiter is found, so read it as bytes for proper parsing.
                return schema_validation(schema_matching(sanitize_columns(c)))
                
def upload(file_name, file, table):
        table_name = table+"."+file_name
        bq.load_table_from_dataframe(file, table_name, job_config=job_config).result()
        bq.query(vectorization_query)

def read_data(bucket_name, blob_name, table_name, batch):
    bucket = pantry.bucket(bucket_name) #Retrieves and iterates the contents in the bucket.
    blobby = bucket.list_blobs(prefix=blob_name)
    file_batch = []
    for file in blobby:
        if (not file.name.endswith("/") and not file.name.endswith(".DS_Store") and not file.name.endswith("audit_ground_truth.csv")):
            if "accounts_master" in file.name:
                job_config2 = bigquery.LoadJobConfig(write_disposition="WRITE_APPEND"
                )
                print(table_name+"."+Path(file.name).stem)
                a_m = pd.read_csv(file.open('rb'))
                a_m["Account_Owner_Hashed"] = a_m["Account_Owner"].apply(hash)
                a_m["Account_ID"] = a_m["Account_ID"].astype(str).str.upper()
                a_m = a_m.drop(columns=["Account_Owner"])
                bq.load_table_from_dataframe(a_m, table_name+"."+Path(file.name).stem, job_config=job_config2).result()
            try:
                file_name = Path(file.name).stem
                if (file.name.endswith(".xlsx") or file.name.endswith(".xls")):
                    file = find_data_excel(file)
                    if batch == True:
                        file_batch.append(file)
                elif (file.name.endswith(".csv")):
                    file = find_delimiter(file)
                    if batch == True:
                        file_batch.append(file)
                if batch == False:
                    upload(file_name, file, table_name)
            except Exception as e:
                print(f"Error processing file {file_name}: {e}")
    if file_batch and batch == True:
        batch = pd.concat(file_batch, ignore_index=True)
        batch["Vector"] = None
        upload("master_file", batch, table_name)

def hash(value):
    value = hashlib.sha256(str(value).encode('utf-8')).hexdigest()
    return value

def upload_file(file, bucket_name, blob_name):
    try:
            bucket = pantry.bucket(bucket_name)
            blob = bucket.blob(blob_name)
            if not bucket.exists():
                #raise ValueError(f"Bucket '{bucket.name}' does not exist.")
                print("error")
            elif blob.exists():
                raise ValueError(f"Blob '{blob_name}' already exists inside of {bucket.name}.")
            else:
                stream = getattr(file, "file", file)
                stream.seek(0)
                blob.upload_from_file(stream, if_generation_match=0)
    except ValueError as e:
            print("Try again")
    except NotFound as n:
            print("Destination not found, try fixing destination.")


print(quarantine)
#With the batch it's: python parser.py  22.34s user 3.43s system 4% cpu 9:58.21 total
#Without the batch (previous method) 26.02s user 4.10s system 5% cpu 9:34.02 total
#With the batch number 2: python parser.py  21.76s user 3.66s system 4% cpu 8:53.32 total
#Without the batch number 2: 
#Guess the idiot who didn't optimize the server closest to home
#BATCH RUN: python parser.py  19.67s user 2.77s system 22% cpu 1:39.41 total
#NONBATCH RUN: python parser.py  22.22s user 3.45s system 5% cpu 8:00.35 total