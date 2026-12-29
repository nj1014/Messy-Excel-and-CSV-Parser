from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import parser
import retrieval as rag
from google import genai
from pathlib import PurePosixPath

api = FastAPI()

origin = "http://localhost:5173"

api.add_middleware(
    CORSMiddleware,
    allow_origins=[origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class input_validation(BaseModel):
    bucket_name: str
    blob_name: str
    destination: str
    batch: bool | None = True

class retrieval_input(BaseModel):
    user_question: str
    #project_id: str
    #location : str

@api.get('/')
def get_docs():
    return RedirectResponse(url='/docs')

@api.post("/upload")
def upload_file(files: list[UploadFile], background_task: BackgroundTasks):
    try:
        for ob in files:
            ob.file.seek(0)
            parser.upload_file(
                file=ob,
                blob_name=str(ob.filename),
                bucket_name="parserbucket103982",
            )
        blob_name = files[0].filename.partition("/")[0] + files[0].filename.partition("/")[1]
        file_validate(bucket = "parserbucket103982", table = "rugged-coil-514202-s2.final_dataset_vectored", blob = blob_name, background=background_task)    
        return {
            "status": "SUCCESS",
            "message": "YOUR FILE HAS BEEN UPLOADED SUCCESSFULLY",
        }
    except HTTPException as e:
        raise HTTPException(status_code=500, detail=str(e))

@api.post("/parse")
def file_validate(background: BackgroundTasks, bucket: str, table: str, blob: str):
    try:
        background.add_task(
            parser.read_data,
            bucket_name = bucket,
            blob_name = blob,
            table_name = table,
            batch = True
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
        response = rag.question(user_question=request.user_question, top_k=5)
        return {
            "status": "SUCCESS",
            "message": "YOUR DATA HAS BEEN RETRIEVED SUCCESSFULLY",
            "data": response["answer"]
        }
    except HTTPException as e:
        raise HTTPException(status_code=500, detail=str(e))

