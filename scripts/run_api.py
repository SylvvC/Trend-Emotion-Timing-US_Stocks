#!/usr/bin/env python
"""Start the FastAPI server."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uvicorn
from core.config import config

if __name__ == "__main__":
    uvicorn.run(
        "services.api:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=True,
        log_level="info",
    )
