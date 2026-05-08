# app/downloader.py
import yt_dlp
import re
import aiohttp
from typing import Optional, Dict
from urllib.parse import urlparse, parse_qs

class InstagramDownloader:
    def __init__(self):
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    
    def validate_url(self, url: str) -> Dict:
        """Validate and identify Instagram URL type"""
        url_types = {
            'reel': r'instagram\.com/reel/',
            'post': r'instagram\.com/p/',
            'tv': r'instagram\.com/tv/',
        }
        
        for media_type, pattern in url_types.items():
            if re.search(pattern, url):
                return {'valid': True, 'type': media_type}
        
        return {'valid': bool(re.search(r'instagram\.com/', url)), 'type': 'unknown'}
    
    def clean_url(self, url: str) -> str:
        """Remove tracking parameters from URL"""
        parsed = urlparse(url)
        clean_params = {k: v for k, v in parse_qs(parsed.query).items() 
                       if not k.startswith('utm_') and k not in ['igsh', 'ig_mid', 'from']}
        
        from urllib.parse import urlunparse
        clean_url = urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            '&'.join([f"{k}={v[0]}" for k, v in clean_params.items()]) if clean_params else '',
            parsed.fragment
        ))
        return clean_url
    
    def clean_title(self, title: str, max_length: int = 60) -> str:
        """Clean and shorten video title"""
        if not title:
            return "Instagram Video"
        
        # Remove common patterns
        title = re.sub(r'Instagram\s*video\s*from\s*', '', title, flags=re.IGNORECASE)
        title = re.sub(r'#\w+', '', title)  # Remove hashtags
        title = re.sub(r'@\w+', '', title)  # Remove mentions
        title = re.sub(r'https?://\S+', '', title)  # Remove URLs
        
        # Remove extra whitespace
        title = ' '.join(title.split())
        
        # Truncate if too long
        if len(title) > max_length:
            title = title[:max_length] + "..."
        
        return title.strip() or "Instagram Video"
    
    async def download_video(self, url: str, quality: str = "best"):
        """Primary method using yt-dlp"""
        quality_map = {
            "best": "best[ext=mp4]/best",
            "high": "best[height<=1080][ext=mp4]",
            "medium": "best[height<=720][ext=mp4]",
            "low": "best[height<=480][ext=mp4]",
        }
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'format': quality_map.get(quality, quality_map['best']),
            'user_agent': self.user_agent,
            'ignoreerrors': True,
            'no_check_certificate': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if not info:
                    return {'success': False, 'error': 'No video info extracted'}
                
                video_url = info.get('url')
                thumbnail = info.get('thumbnail', '')
                duration = info.get('duration', 0)
                title = self.clean_title(info.get('title', ''))
                username = info.get('uploader', '')
                width = info.get('width', 0)
                height = info.get('height', 0)
                
                # Try to get best quality
                if 'formats' in info:
                    for f in info['formats']:
                        if f.get('height') and f.get('height') >= 720:
                            if f.get('url'):
                                video_url = f.get('url')
                                break
                
                return {
                    'success': True,
                    'video_url': video_url,
                    'thumbnail': thumbnail,
                    'title': title,
                    'username': username,
                    'duration': duration,
                    'width': width,
                    'height': height,
                    'method': 'yt-dlp'
                }
        except Exception as e:
            return {'success': False, 'error': str(e), 'method': 'yt-dlp'}
    
    async def fallback_download(self, url: str):
        """Fallback method using free API"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "https://saveinsta.app/api/ajax",
                    data={"q": url, "lang": "en"},
                    headers={
                        'User-Agent': self.user_agent,
                        'X-Requested-With': 'XMLHttpRequest',
                        'Content-Type': 'application/x-www-form-urlencoded'
                    },
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        video_url = data.get('video') or data.get('media')
                        if video_url:
                            return {
                                'success': True,
                                'video_url': video_url,
                                'thumbnail': data.get('thumbnail', ''),
                                'title': "Instagram Video",
                                'username': "Unknown",
                                'duration': 0,
                                'method': 'fallback'
                            }
        except Exception as e:
            print(f"Fallback error: {e}")
        
        return {'success': False, 'error': 'All download methods failed'}