# app/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
from datetime import datetime
import uvicorn

from .models import DownloadRequest, VideoResponse
from .downloader import InstagramDownloader

# Initialize FastAPI app
app = FastAPI(
    title="Instagram Video Downloader API",
    description="Download Instagram reels, posts, and videos",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://www.shopyor.com",
        "https://shopyor.com",
        "http://localhost:3000",
        "http://localhost:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize downloader
downloader = InstagramDownloader()

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Instagram Video Downloader API",
        "version": "1.0.0",
        "status": "active",
        "environment": os.getenv("ENVIRONMENT", "production"),
        "endpoints": {
            "POST": "/api/download - Download Instagram video",
            "GET": "/api/health - Health check",
            "GET": "/docs - Interactive documentation"
        }
    }

@app.get("/api/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.post("/api/download", response_model=VideoResponse)
async def download_video(request: DownloadRequest):
    """
    Download Instagram video from provided URL
    
    - **url**: Instagram video/reel/post URL
    - **quality**: Video quality (best, high, medium, low)
    """
    try:
        url_str = str(request.url)
        
        # Validate URL
        validation = downloader.validate_url(url_str)
        if not validation['valid']:
            raise HTTPException(
                status_code=400, 
                detail="Invalid Instagram URL. Please use a public reel, post, or video URL."
            )
        
        # Clean URL (remove tracking parameters)
        url_str = downloader.clean_url(url_str)
        
        # Try primary download method
        result = await downloader.download_video(url_str, request.quality)
        
        # If primary fails, try fallback
        if not result['success']:
            result = await downloader.fallback_download(url_str)
        
        # If both fail, return error
        if not result['success']:
            raise HTTPException(
                status_code=500, 
                detail=result.get('error', 'Failed to download video. Make sure it\'s a public video.')
            )
        
        # Return successful response
        return {
            "success": True,
            "data": {
                "videoUrl": result['video_url'],
                "thumbnail": result.get('thumbnail', ''),
                "title": result.get('title', 'Instagram Video'),
                "username": result.get('username', 'Unknown'),
                "duration": result.get('duration', 0),
                "method": result.get('method', 'unknown')
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 3001))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=False
    )