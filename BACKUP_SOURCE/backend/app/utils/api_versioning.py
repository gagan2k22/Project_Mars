"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
║                                                                                ║
║  This codebase was designed, architected, and implemented under the           ║
║  direction and authorship of Gagan Sharma. The system architecture,          ║
║  database design, API structure, and business logic are original works.      ║
║                                                                                ║
║  Unauthorized use, reproduction, modification, or redistribution of this      ║
║  software or any portion thereof without explicit written permission from     ║
║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
║  infringement.                                                                ║
║                                                                                ║
║  For licensing inquiries: Contact Gagan Sharma                                ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
"""

"""
GAP 10 FIX: API Versioning Strategy

Implements API versioning to enable safe evolution of APIs without breaking existing clients.

Strategy:
- Current APIs remain at root level (backward compatible)
- New v1 prefix added for explicit versioning
- Both routes work simultaneously
- Future versions (v2, v3) can be added without breaking v1

NO BREAKING CHANGES - Existing APIs continue to work
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse


# API Version Configuration
API_VERSION = "1.0.0"
API_VERSION_PREFIX = "/api/v1"


def create_versioned_router(router: APIRouter, version: str = "v1") -> APIRouter:
    """
    Create a versioned copy of a router.
    
    Args:
        router: Original router
        version: API version (e.g., 'v1', 'v2')
    
    Returns:
        New router with version prefix
    """
    versioned_router = APIRouter(
        prefix=f"/api/{version}",
        tags=[f"API {version.upper()}"] + (router.tags or [])
    )
    
    # Copy all routes from original router
    for route in router.routes:
        versioned_router.routes.append(route)
    
    return versioned_router


def get_api_version_info() -> dict:
    """
    Get API version information.
    
    Returns:
        Dictionary with version details
    """
    return {
        "version": API_VERSION,
        "prefix": API_VERSION_PREFIX,
        "supported_versions": ["v1"],
        "latest_version": "v1",
        "deprecation_policy": "Versions supported for minimum 12 months after deprecation notice"
    }


# Version info endpoint
version_router = APIRouter()


@version_router.get("/api/version")
async def get_version():
    """Get API version information"""
    return get_api_version_info()


@version_router.get("/api/v1/version")
async def get_v1_version():
    """Get API v1 version information"""
    return {
        **get_api_version_info(),
        "message": "You are using API v1"
    }


@version_router.get("/health")
@version_router.get("/api/v1/health")
async def health_check():
    """Health check endpoint (available in all versions)"""
    return {
        "status": "healthy",
        "version": API_VERSION,
        "service": "OPEX Manager API"
    }


# Middleware to add version headers
async def add_version_headers(request: Request, call_next):
    """
    Middleware to add API version headers to all responses.
    
    Headers added:
    - X-API-Version: Current API version
    - X-API-Supported-Versions: List of supported versions
    """
    response = await call_next(request)
    
    if isinstance(response, JSONResponse):
        response.headers["X-API-Version"] = API_VERSION
        response.headers["X-API-Supported-Versions"] = "v1"
    
    return response


# Version deprecation notice
class APIDeprecationNotice:
    """
    Manages API version deprecation notices.
    """
    
    deprecated_versions = {}  # {version: deprecation_date}
    
    @classmethod
    def add_deprecation(cls, version: str, deprecation_date: str, sunset_date: str):
        """
        Add a deprecation notice for an API version.
        
        Args:
            version: API version (e.g., 'v1')
            deprecation_date: Date when deprecation was announced
            sunset_date: Date when version will be removed
        """
        cls.deprecated_versions[version] = {
            "deprecation_date": deprecation_date,
            "sunset_date": sunset_date,
            "message": f"API {version} is deprecated and will be removed on {sunset_date}"
        }
    
    @classmethod
    def get_deprecation_notice(cls, version: str) -> dict:
        """Get deprecation notice for a version"""
        return cls.deprecated_versions.get(version)
    
    @classmethod
    def is_deprecated(cls, version: str) -> bool:
        """Check if a version is deprecated"""
        return version in cls.deprecated_versions


# Example usage in main.py:
"""
from app.utils.api_versioning import create_versioned_router, version_router

# Include version info router
app.include_router(version_router)

# Create versioned routers (optional - for future use)
# v1_budgets = create_versioned_router(budgets.router, "v1")
# app.include_router(v1_budgets)

# Current routers continue to work at root level (backward compatible)
app.include_router(budgets.router, prefix="/budgets", tags=["Budgets"])
"""
