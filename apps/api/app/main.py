"""StrataAlpha API — FastAPI application entry point."""



from contextlib import asynccontextmanager



from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware



from apps.api.app.config import get_settings

from apps.api.app.routes import health, theses, companies, documents, portfolios, memos, workflows, search





@asynccontextmanager

async def lifespan(app: FastAPI):

    """Startup and shutdown lifecycle."""

    settings = get_settings()

    # Setup SSL certs for outbound requests

    import os

    if settings.ssl_cert_file:

        os.environ.setdefault("SSL_CERT_FILE", settings.ssl_cert_file)

        os.environ.setdefault("REQUESTS_CA_BUNDLE", settings.requests_ca_bundle)



    yield

    # Cleanup (close pools, etc.) would go here





def create_app() -> FastAPI:

    """Application factory."""

    settings = get_settings()



    app = FastAPI(

        title="StrataAlpha",

        description="Multi-agent equity research and portfolio diagnostics platform",

        version="0.1.0",

        lifespan=lifespan,

        debug=settings.debug,

    )



    # CORS

    app.add_middleware(

        CORSMiddleware,

        allow_origins=["http://localhost:3000", "http://localhost:5173"],

        allow_credentials=True,

        allow_methods=["*"],

        allow_headers=["*"],

    )



    # Register routers

    app.include_router(health.router)

    app.include_router(companies.router, prefix="/api/v1")

    app.include_router(documents.router, prefix="/api/v1")

    app.include_router(theses.router, prefix="/api/v1")

    app.include_router(portfolios.router, prefix="/api/v1")

    app.include_router(memos.router, prefix="/api/v1")

    app.include_router(workflows.router, prefix="/api/v1")

    app.include_router(search.router, prefix="/api/v1")



    return app





app = create_app()


