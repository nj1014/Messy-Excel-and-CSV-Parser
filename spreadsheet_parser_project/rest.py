from fastapi import FastAPI, HTTPException, BackgroundTasks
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
def file_validate(request: input_validation, background: BackgroundTasks):
    try:
        background.add_task(
            parser.read_data,
            bucket = request.bucket_name,
            blob = request.blob_name,
            destination = request.destination,
        )
        return {
            "status": "YOYOYOYYOY",
            "message": "YOUR FILE HAS PARSED SUCCESSFULLY"
        }
    except HTTPException as e:
        raise HTTPException(status_code=500, detail=str(e))
#"rugged-coil-514202-s2.pydantic_parsing_test"

