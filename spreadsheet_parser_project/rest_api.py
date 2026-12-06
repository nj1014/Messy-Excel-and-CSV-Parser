from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
import parser
import retrieval as rag

api = FastAPI()
class input_validation(BaseModel):
    bucket_name: str
    blob_name: str
    destination: str
    batch: bool | None = True


@api.get('/')
def get_root():
    return {"message": "Hello!"}

@api.post("/parse")
def file_validate(request: input_validation, background: BackgroundTasks):
    try:
        background.add_task(
            parser.read_data,
            bucket = request.bucket_name,
            blob = request.blob_name,
            destination = request.destination,
            batch = request.batch
        )
        return {
            "status": "YOYOYOYYOY",
            "message": "YOUR FILE HAS PARSED SUCCESSFULLY"
        }
    except HTTPException as e:
        raise HTTPException(status_code=500, detail=str(e))
#"rugged-coil-514202-s2.pydantic_parsing_test"

@api.post("/retrieve")
def retrieve_data(user_question: str, context: str, background: BackgroundTasks):
    try:
        background.add_task(rag.retrieve)
        from rag import rag_generation
        response = rag_generation(user_question, context)
        return {
            "status": "success",
            "message": response
        }
    except HTTPException as e:
        raise HTTPException(status_code=500, detail=str(e))

