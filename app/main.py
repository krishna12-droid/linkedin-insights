from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from app.routers import insights
from app.database import engine, Base

app = FastAPI(
    title="LinkedIn Insights Service",
    description="API to check insights of a given LinkedIn Page",
    version="1.0.0",
    docs_url="/docs",  # Keep default Swagger
    redoc_url=None     # Disable default Redoc to save space/route
)

# Create tables on startup (for demo purposes)
@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

app.include_router(insights.router, prefix="/api/v1")

@app.get("/", include_in_schema=False)
def read_root():
    return {"message": "Welcome to LinkedIn Insights Service. Visit /docs/elements for API interactions."}

@app.get("/docs/elements", response_class=HTMLResponse, include_in_schema=False)
async def stoplight_elements():
    return """
    <!doctype html>
    <html lang="en">
      <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
        <title>LinkedIn Insights - API Docs</title>
        <!-- Embed elements-api web component -->
        <script src="https://unpkg.com/@stoplight/elements/web-components.min.js"></script>
        <link rel="stylesheet" href="https://unpkg.com/@stoplight/elements/styles.min.css">
      </head>
      <body>
        <elements-api
          apiDescriptionUrl="/openapi.json"
          router="hash"
          layout="sidebar"
        />
      </body>
    </html>
    """
