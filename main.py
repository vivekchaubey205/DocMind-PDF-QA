import os
import uuid
from pydantic import BaseModel
from models import PDFDocument   
from sqlalchemy.orm import Session
from rag.chunking import chunk_text
from database import engine, Base, get_db
from pdf_reader import extract_text_from_pdf
from rag.answer_service import generate_answer
from fastapi import FastAPI, File, HTTPException, UploadFile,Depends
from rag.vector_store import delete_pdf_vectors, search_chunks, store_chunks

Base.metadata.create_all(bind=engine)

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)
app = FastAPI(title="PDF Question Answering API")

@app.get("/")
def read_root():
    return {"msg": "DocuMind AI RAG Chatbot"}

@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    file_path = None
    pdf = None

    try:

        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed"
            )

        # Read file
        contents = await file.read()

        if not contents.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file"
            )

        # Generate unique filename
        unique_filename = (
            f"{uuid.uuid4()}_{os.path.basename(file.filename)}"
        )

        file_path = os.path.join(
            UPLOAD_DIR,
            unique_filename
        )

        # Save PDF
        with open(file_path, "wb") as f:
            f.write(contents)

        # Extract PDF text
        

        extracted_text, total_pages = extract_text_from_pdf(file_path)

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No text found in this PDF"
            )

        # Save PDF in SQL database
        pdf = PDFDocument(
            filename=file.filename,
            file_path=file_path,
            extracted_text=extracted_text
        )

        db.add(pdf)
        db.commit()
        db.refresh(pdf)

        # Generate chunks
        chunks = chunk_text(extracted_text)

        # Store embeddings in ChromaDB
        total_chunks = store_chunks(
            pdf_id=pdf.id,
            chunks=chunks
        )

        return {
            "pdf_id": pdf.id,
            "filename": pdf.filename,
            "total_pages": total_pages,
            "total_chunks": total_chunks,
            "message": "PDF uploaded successfully"
        }

    except HTTPException:
        raise

    except Exception as e:

        db.rollback()

        if pdf is not None:
            try:
                delete_pdf_vectors(pdf.id)
                db.delete(pdf)
                db.commit()
            except Exception:
                db.rollback()

        if file_path and os.path.exists(file_path):
            os.remove(file_path)

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


class AskQuestionRequest(BaseModel):
    pdf_id: int
    question: str

@app.post("/ask/question")
def ask_question(
    request: AskQuestionRequest,
    db: Session = Depends(get_db)
):

    try:

        # Find PDF using PDF ID
        pdf = db.query(PDFDocument).filter(
            PDFDocument.id == request.pdf_id
        ).first()

        if not pdf:
            raise HTTPException(
                status_code=404,
                detail="PDF not found"
            )

        # Search relevant chunks
        relevant_chunks = search_chunks(
            question=request.question,
            pdf_id=pdf.id,
            top_k=3
        )
        if not relevant_chunks:
            raise HTTPException(
                status_code=404,
                detail="No relevant chunks found"
            )

        # Combine chunks into context
        context = "\n\n".join(
            relevant_chunks
        )

        # Generate answer using Ollama
        answer = generate_answer(
            question=request.question,
            context=context
        )

        return {
            "pdf_id": pdf.id,
            "filename": pdf.filename,
            "question": request.question,
            "relevant_chunks": len(relevant_chunks),
            "answer": answer,
            "message": "Answer generated successfully"
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )