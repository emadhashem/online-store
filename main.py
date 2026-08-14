from fastapi import FastAPI
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from common.rate_limit import limiter

# routers
from routers.auth import auth_router
app = FastAPI()

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/health")
async def root():
    return {"message": "Hello World"}


app.include_router(auth_router.router)
