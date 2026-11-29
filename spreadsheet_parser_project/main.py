from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import parser

api = FastAPI()
class input_validation(BaseModel):
    bucket_name: str
    blob_name: str
    destination: str


@api.get('/')
def get_root():
    return {"message": "Hellowwww!"}

@api.post("/parse")
def file_validate(request: input_validation):
    bucket = request.bucket_name
    blob = request.blob_name
    destination = request.destination
    parser.read_data(bucket, blob, destination)
    return {
        "status": "YOYOYOYYOY",
        "message": "YOUR FILE HAS PARSED SUCCESSFULLY"
    }
#"rugged-coil-514202-s2.pydantic_parsing_test"

