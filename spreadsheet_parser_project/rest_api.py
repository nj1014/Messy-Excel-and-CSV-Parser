from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import parser
import retrieval as rag
from google import genai

api = FastAPI()
class input_validation(BaseModel):
    bucket_name: str
    blob_name: str
    destination: str
    batch: bool | None = True

class retrieval_input(BaseModel):
    user_question: str
    project_id: str
    location : str

@api.get('/')
def get_docs():
    return RedirectResponse(url='/docs')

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
def retrieve_data(request: retrieval_input):
    try:
        response = rag.question(user_question=request.user_question, top_k=5, ai_client = genai.Client(vertexai=True, project=request.project_id, location=request.location))
        return {
            "status": "SUCCESS",
            "message": "YOUR DATA HAS BEEN RETRIEVED SUCCESSFULLY",
            "data": response["answer"]
        }
    except HTTPException as e:
        raise HTTPException(status_code=500, detail=str(e))

