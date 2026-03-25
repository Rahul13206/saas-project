import os
import uuid
from fastapi import UploadFile, HTTPException
import aiofiles

UPLOAD_DIR = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "docx"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

async def save_upload_file(file: UploadFile) -> str:
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        
    filename = file.filename or ""
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
        
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max size is 10MB")
        
    new_filename = f"{uuid.uuid4()}.{ext}" if ext else str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, new_filename)
    
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(file_bytes)
        
    return file_path
