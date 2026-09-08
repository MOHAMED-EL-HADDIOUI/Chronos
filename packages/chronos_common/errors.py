from fastapi.responses import JSONResponse
def err(code: str, message: str, trace_id: str = "-", status: int = 400):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "trace_id": trace_id}})
