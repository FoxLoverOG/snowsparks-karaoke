import discord  
import asyncio 
from Models import TrackQueue  

class MusicPlayer:  
    def __init__(self, voice_client, queue, config):  
        self.voice_client = voice_client  
        self.queue = queue or TrackQueue()  
        self.config = config  

        self.volume = config.get("default_volume", 0.5)  

        self.loop_track = False
        self.current_track = None  
        self.paused = False  

    def _create_audio_source(self, track):  
        ffmpeg_options = {  
            "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",  
            "options": "-vn"  
        }

        source = discord.FFmpegPCMAudio(  
            track.stream_url,  
            **ffmpeg_options  
        )

        return discord.PCMVolumeTransformer(source, volume=self.volume)  

    def _after_track(self, error):  
        if error:  
            print(f"Playback error: {error}")  

        if not self.voice_client or not self.voice_client.is_connected():  
            return  

        if self.loop_track and self.current_track:
            source = self._create_audio_source(self.current_track)
            self.voice_client.play(source, after=self._after_track)
        else:
            asyncio.run_coroutine_threadsafe(  
                self._play_next_async(),  
                self.voice_client.loop  
            )

    async def _play_next_async(self):  
        self.play_next()  

    async def ensure_voice(self, ctx):  
        if self.voice_client and self.voice_client.is_connected():  
            return True  

        if ctx.author.voice is None:  
            await ctx.send("Sowwy, but you aren't connected to a voice channel! OnO")  
            return False  

        self.voice_client = await ctx.author.voice.channel.connect()  
        return True  

    async def leave_voice(self):  
        if self.voice_client:  
            self.reset()  
            await self.voice_client.disconnect()  
            self.voice_client = None  

    def set_volume(self, volume):  
        self.volume = max(0.0, min(volume, 1.0))  

        if self.voice_client and self.voice_client.source:  
            self.voice_client.source.volume = self.volume  

    def skip_to(self, value):
        try:
            value = int(value)
        except ValueError:
            return

        if not self.voice_client or not self.voice_client.is_connected():
            return

        if 0 <= value < len(self.queue.tracks):
            del self.queue.tracks[:value]
            if self.voice_client:
                self.voice_client.stop()
        else:
            return

    def play_next(self):  
        if not self.voice_client or not self.voice_client.is_connected():  
            return  

        if self.queue.is_empty():  
            self.current_track = None  
            return  

        self.current_track = self.queue.next()  
        self.paused = False  

        source = self._create_audio_source(self.current_track)  

        self.voice_client.play(  
            source,  
            after=self._after_track  
        )

    def skip(self):  
        if self.voice_client:  
            self.voice_client.stop()  

    def shuffle(self):  
        if self.voice_client and self.voice_client.is_connected():  
            self.queue.shuffle()

    def stop(self):  
        self.queue.tracks.clear()  
        self.reset()  

    def pause(self):  
        if self.voice_client and self.voice_client.is_playing():  
            self.voice_client.pause()  
            self.paused = True  

    def resume(self):  
        if self.voice_client and self.voice_client.is_paused():  
            self.voice_client.resume()  
            self.paused = False  

    def reset(self):  
        if self.voice_client and (  
            self.voice_client.is_playing() or self.voice_client.is_paused()  
        ):
            self.voice_client.stop()  

        self.queue.tracks.clear()  
        self.current_track = None  
        self.paused = False  

def format_duration(seconds):  
    if seconds is None:  
        return "??:??"  

    minutes = seconds // 60  
    seconds %= 60  
    return f"{minutes}:{seconds:02d}"  
