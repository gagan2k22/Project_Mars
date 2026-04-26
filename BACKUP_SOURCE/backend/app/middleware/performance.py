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
backend/app/middleware/performance.py
Middleware for monitoring API performance and response times
"""
import time
from fastapi import Request
from app.utils.logger import logger

async def performance_monitoring(request: Request, call_next):
    """
    🔐 MONITORING ACTIVATION: Request timing middleware
    Tracks execution time and logs slow requests (> 500ms)
    """
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    formatted_process_time = f"{process_time:.4f}"
    
    # Add timing header to response
    response.headers["X-Process-Time"] = formatted_process_time
    
    # Log requests
    status_code = response.status_code
    method = request.method
    url = request.url.path
    
    log_msg = f"{method} {url} - {status_code} ({formatted_process_time}s)"
    
    if process_time > 0.5:
        logger.warning(f"⚠️ SLOW REQUEST: {log_msg}")
    elif status_code >= 400:
        logger.error(f"❌ FAILED REQUEST: {log_msg}")
    else:
        # Avoid logging health checks to keep logs clean
        if "/api/health" not in url:
            logger.info(log_msg)
            
    return response
