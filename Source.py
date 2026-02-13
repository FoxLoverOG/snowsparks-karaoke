from yt_dlp import YoutubeDL  
from Models import Track  
import asyncio  

ydl_opts = {  
    'format': 'bestaudio/best',  
    'quiet': True,  
    'noplaylist': False,  
    'js_runtimes': {  
        'node': {  
            'path': r'C:\Program Files\nodejs\node.exe'  
        }
    },

    'remote_components': {  
        'ejs:github': {}  
    }
}

async def resolve(query, requester=None):  
    loop = asyncio.get_running_loop()  

    def _extract():  
        with YoutubeDL(ydl_opts) as ydl:  
            return ydl.extract_info(query, download=False)  

    info = await loop.run_in_executor(None, _extract)  

    tracks = []  

    if "entries" in info:  
        for entry in info["entries"]:  
            if entry is None:  
                continue  

            tracks.append(  
                Track(  
                    title=entry.get("title") or "Unknown Track",  
                    duration=(int(entry.get("duration") or 0)),  
                    source=(entry.get("extractor_key") or "unknown").lower(),  
                    stream_url=entry.get("url"),  
                    requester=requester  
                )
            )
    else:  
        tracks.append(  
            Track(  
                title=info.get("title") or "Unknown Track",  
                duration=(int(info.get("duration") or 0)),  
                source=(info.get("extractor_key") or "unknown").lower(),  
                stream_url=info.get("url"),  
                requester=requester  
            )
        )

    return tracks  
