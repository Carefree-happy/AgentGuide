from fastapi.applications import FastAPI

app = FastAPI()

@app.get("/hi")
def hi():
    return {"ok": True, "received": "Hello, sunshine! "}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
