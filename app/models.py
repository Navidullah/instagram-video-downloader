# app/models.py
from pydantic import BaseModel, HttpUrl
from typing import Optional, List

class DownloadRequest(BaseModel):
    """Request model for video download endpoint"""
    url: HttpUrl = HttpUrl(..., description="Instagram video/reel/post URL")
    quality: Optional[str] = "best"  # Options: best, high, medium, low

class VideoResponse(BaseModel):
    """Response model for successful download"""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None

class VideoInfo(BaseModel):
    """Video information model"""
    video_url: str
    thumbnail: Optional[str] = None
    title: Optional[str] = None
    username: Optional[str] = None
    duration: Optional[int] = 0
    quality: Optional[str] = "best"
    width: Optional[int] = None
    height: Optional[int] = None