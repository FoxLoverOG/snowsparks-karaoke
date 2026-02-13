import asyncio
import json
from discord.ext import commands
from Source import resolve
from Player import format_duration
from PlayerManager import get_player
import platform
import os
import time  

def is_url(text: str) -> bool:
    return text.startswith("http://") or text.startswith("https://")

class MusicCommands(commands.Cog):  
    def __init__(self, bot, config, presets):  
        self.bot = bot  
        self.config = config  
        self.presets = presets

    @commands.Cog.listener()
    async def on_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send("You're missing an argument... ~w~''")

    @commands.command(name="play")
    async def play(self, ctx, *, query):
        player = get_player(ctx.guild, self.config)
        engine = self.config.get("engine")

        query = query.strip()

        if not is_url(query):
            query = f"{engine}:{query}"

        if not await player.ensure_voice(ctx):
            return

        tracks = await resolve(query, requester=ctx.author)

        for track in tracks:  
            player.queue.add(track)  

        if player.current_track is None:  
            player.play_next()

        await ctx.send(f"Added {len(tracks)} track(s) to the queue!")  

    @commands.command(name="searchengine")
    async def searchengine(self, ctx, value: str, *args):
        player = get_player(ctx.guild, self.config)

        if not value:
            await ctx.send("You didn't tell me what to use... @w@?")
            return

        if value.lower() == "youtube":
            self.config.set("engine", "ytsearch")
            await ctx.send("Search engine was set to YouTube! :3")
        elif value.lower() == "soundcloud":
            self.config.set("engine", "scsearch")
            await ctx.send("Search engine was set to SoundCloud! :3")
        else:
            await ctx.send("That's not a valid search engine, sowwy! The valid options are YouTube, and SoundCloud! uvu")

    @commands.command(name="join")  
    async def join(self, ctx, *args):  
        player = get_player(ctx.guild, self.config)  
        await player.ensure_voice(ctx)  

    @commands.command(name="leave")  
    async def leave(self, ctx, *args):  
        player = get_player(ctx.guild, self.config)  
        await player.leave_voice()  

    @commands.command(name="pause")  
    async def pause(self, ctx, *args):  
        player = get_player(ctx.guild, self.config)  
        if ctx.author.voice is None:  
            await ctx.send("Sowwy, but you aren't connected to a voice channel! OnO")  
        else:  
            player.pause()  
            await ctx.send("Paused playback. :3")  

    @commands.command(name="resume")  
    async def resume(self, ctx, *args):  
        player = get_player(ctx.guild, self.config)  
        if ctx.author.voice is None:  
            await ctx.send("Sowwy, but you aren't connected to a voice channel! OnO")  
        else:  
            player.resume()  
            await ctx.send("Resumed playback. :3")  

    @commands.command(name="stop")  
    async def stop(self, ctx, *args):  
        player = get_player(ctx.guild, self.config)  
        if ctx.author.voice is None:  
            await ctx.send("Sowwy, but you aren't connected to a voice channel! OnO")  
        else:  
            player.stop()  
            await ctx.send("Stopped playback, and cleared the quwue. ;3")  

    @commands.command(name="skipto")
    async def skipto(self, ctx, value, *args):
        player = get_player(ctx.guild, self.config)

        if ctx.author.voice is None:
            await ctx.send("Sowwy, but you aren't connected to a voice channel! OnO")
            return

        try:
            value = int(value) - 1
        except ValueError:
            await ctx.send("That's not the index of a song, silly! X3")
            return

        if not player.voice_client or not player.voice_client.is_connected():
            await ctx.send("Sowwy, but I am not connected to a voice channel! OnO")

        if 0 <= value < len(player.queue.tracks):
            tracks = player.queue.list()
            songtitle = tracks[value].title

            player.skip_to(value)
            await ctx.send(f"Skipped to {songtitle}! :3")
        else:
            await ctx.send("That's not a valid song index, sowwy! ;w;")
            return

    @commands.command(name="skip")  
    async def skip(self, ctx, *args):  
        player = get_player(ctx.guild, self.config)  
        if ctx.author.voice is None:  
            await ctx.send("Sowwy, but you aren't connected to a voice channel! OnO")  
        else:  
            player.skip()  
            await ctx.send("Skipped the current sowong and now playing the next! uvu")  

    @commands.command(name="volume")  
    async def volume(self, ctx, value, *args):  
        player = get_player(ctx.guild, self.config)  
        value = int(value)
        value = max(0, min(value, 100))  
        player.set_volume(value / 100)  
        self.config.set("default_volume", value / 100)  
        await ctx.send(f"Volume set to {value}%! :D")  

    @commands.command(name="queue")
    async def queue(self, ctx, *args):
        player = get_player(ctx.guild, self.config)
        tracks = player.queue.list()

        if not tracks:
            await ctx.send("The queue is empty, sadly... put something in it, you silly!!")
            return

        page = 0
        page_size = 10

        def get_page_slice(page):
            start_index = page * page_size
            end_index = start_index + page_size
            return tracks[start_index:end_index], start_index

        def format_page(page_tracks, start_index):
            lines_formatted = []
            start_value = start_index + 1

            for index, track in enumerate(page_tracks, start=start_value):
                duration = format_duration(track.duration)
                lines_formatted.append(f"**{index}.** {track.title} `[{duration}]`")

            return lines_formatted

        
        page_tracks, start_index = get_page_slice(page)
        lines = format_page(page_tracks, start_index)

        message = await ctx.send(
            "🎶 **Current Queue:**\n" + "\n".join(lines)
        )

        await message.add_reaction("◀️")
        await message.add_reaction("▶️")

        
        while True:
            def check(reaction, user):
                return (
                        user == ctx.author and
                        reaction.message.id == message.id and
                        str(reaction.emoji) in ["◀️", "▶️"]
                )

            try:
                reaction, user = await self.bot.wait_for(
                    "reaction_add",
                    timeout=60.0,
                    check=check
                )
            except asyncio.TimeoutError:
                break  

            emoji = str(reaction.emoji)

            if emoji == "▶️":
                max_page = (len(tracks) - 1) // page_size
                if page < max_page:
                    page += 1

            elif emoji == "◀️":
                if page > 0:
                    page -= 1

            
            page_tracks, start_index = get_page_slice(page)
            lines = format_page(page_tracks, start_index)

            await message.edit(
                content="🎶 **Current Queue:**\n" + "\n".join(lines)
            )

            
            await message.remove_reaction(reaction.emoji, user)

    @commands.command(name="loop")
    async def loop(self, ctx, *args):
        player = get_player(ctx.guild, self.config)
        player.loop_track = not player.loop_track
        if player.loop_track:
            loop_state = "now looping the current track!"
        else:
            loop_state = "no longer looping the current track!"
        await ctx.send(f"I'm {loop_state} :3 ")

    @commands.command(name="remove")  
    async def remove(self, ctx, index: int, *args):  
        player = get_player(ctx.guild, self.config)  
        tracks = player.queue.list()  

        if not tracks:  
            await ctx.send("Sowwy, nothing there!")  
            return  

        real_index = index - 1  

        removed = player.queue.remove(real_index)  

        if removed is None:  
            await ctx.send("I'm.. not sure what you just told me to remove, but it's not there. o.O")  
            return  

        await ctx.send(  
            f"Removed **{removed.title}** from the queue! :3"  
        )

    @commands.command(name="nowplaying", aliases=["np"])  
    async def nowplaying(self, ctx, *args):  
        player = get_player(ctx.guild, self.config)  
        track = player.current_track  

        if track is None:  
            await ctx.send("Nuffin is actually playin! :p")  
            return  

        duration = format_duration(track.duration)  

        status = "Paused ⏸️" if player.paused else "Playing ▶️"  

        await ctx.send(  
            f"🎧 **Now Playing**\n"  
            f"**{track.title}**\n"  
            f"`{duration}` • {status}\n"  
            f"Requested by: {track.requester.mention}"  
        )

    @commands.command(name="shuffle")
    async def shuffle(self, ctx, *args):
        player = get_player(ctx.guild, self.config)
        player.shuffle()
        await ctx.send("Shuffled. :3")

    @commands.command(name="prefix")
    async def prefix(self, ctx, value: str, *args):
        player = get_player(ctx.guild, self.config)
        self.config.set("prefix", value)
        await ctx.send(f"Prefix set to `{value}`! ^w^")

    @commands.command(name="settings")
    async def settings(self, ctx, *args):
        player = get_player(ctx.guild, self.config)

        prefix = self.config.get("prefix")
        dfvolume = self.config.get("default_volume") * 100
        volume = int(dfvolume)
        dfengine = self.config.get("engine")
        if dfengine == "ytsearch":
            engine = "YouTube"
        else:
            engine = "SoundCloud"

        await ctx.send(f"**Settings:**\n\n`Prefix: {prefix}\nVolume: {volume}\nSearch engine: {engine}`")

    @commands.command(name="boop")  
    async def boop(self, ctx, *args):  
        start = time.perf_counter()  

        message = await ctx.send("Booping...")  

        end = time.perf_counter()  
        ms = int((end - start) * 1000)  

        await message.edit(content=f"beeps after {ms} ms :3")  

    @commands.command(name="help")  
    async def help(self, ctx, *args):  
        await ctx.send("""`**Commands:**
        
play --------- Use a SoundCloud or YouTube link, or search using the current engine!
pause -------- Pause playback!
resume ------- Resume playback!
stop --------- Stop playback!
skip --------- Skip the current song!
skipto ------- Skip to a song in queue by its index!
volume ------- Change the volume!
queue -------- Show the queue!
nowplaying --- Show the currently playing song!
remove ------- Remove a specific song!
boop --------- Test the ping!
searchengine - Set the default search engine! Options are YouTube, and SoundCloud.
settings ----- View the current config settings!
prefix ------- Set the prefix for the bot!
join --------- Join the voice channel!
leave -------- Leave the voice channel!
chain -------- Chain multiple commands together! (!chain !command !command, etc)
stats -------- View the stats of the hardware the bot is running on!
preset ------- Create a preset! (preset _name_ = _command_)
listpresets -- List stored presets!
removepreset - Remove a specific preset by name!
usepreset ---- Use a preset by name!
help --------- Gives you this message!

If the bot is acting up or you discover a bug, ping the server owner! :3`""")  

    @commands.command(name="chain")
    async def chain(self, ctx, *, raw: str):

        functions = {
            "play": self.play.callback,
            "pause": self.pause.callback,
            "resume": self.resume.callback,
            "stop": self.stop.callback,
            "skip": self.skip.callback,
            "volume": self.volume.callback,
            "queue": self.queue.callback,
            "nowplaying": self.nowplaying.callback,
            "remove": self.remove.callback,
            "settings": self.settings.callback,
            "boop": self.boop.callback,
            "help": self.help.callback,
            "searchengine": self.searchengine.callback,
            "prefix": self.prefix.callback,
            "join": self.join.callback,
            "leave": self.leave.callback,
            "skipto": self.skipto.callback,
            "stats": self.stats.callback,
            "shuffle": self.shuffle.callback,
        }

        prefix = self.config.get("prefix")
        chunks = raw.split(prefix)
        chunks = [c.strip() for c in chunks if c.strip()]
        for chunk in chunks:
            parts = chunk.split(maxsplit=1)
            cmd = parts[0].lower()

            args = []

            if len(parts) > 1:
                args = parts[1]

            if cmd in functions:
                if args:
                    if cmd == "play":
                        await functions[cmd](self, ctx, query=args)
                    elif cmd == "prefix":
                        await functions[cmd](self, ctx, value=args)
                    elif cmd == "searchengine":
                        await functions[cmd](self, ctx, value=args)
                    elif cmd == "volume":
                        await functions[cmd](self, ctx, args)
                    elif cmd == "skipto":
                        await functions[cmd](self, ctx, value=args)
                    elif cmd == "remove":
                        await functions[cmd](self, ctx, int(args))
                    else:
                        await functions[cmd](self, ctx)
                else:
                    await functions[cmd](self, ctx)
            else:
                await ctx.send(f"Broke trying to do command {cmd}, are you sure you typed it right?")
                break

    @commands.command(name="preset")
    async def preset(self, ctx, *, raw: str):
        prefix = self.config.get("prefix")
        presets = self.presets.data
        chunks = [c.strip() for c in raw.split("=")]

        name = chunks[0]
        command = chunks[1] if len(chunks) > 1 else None

        if command is None:
            await ctx.send("You didn't actually tell me what command to use in the preset, goof!")
            return

        words = command.split()
        new_words = []

        for w in words:
            if w.startswith(prefix):
                new_words.append("X" + w[len(prefix):])
            else:
                new_words.append(w)

        fcommand = " ".join(new_words)

        presets["presets"][name] = fcommand

        self.presets.save()

        confirmwords = fcommand.split()
        confirmnew_words = []

        for w in confirmwords:
            if w.startswith("X"):
                confirmnew_words.append(prefix + w[1:])
            else:
                confirmnew_words.append(w)

        confirmcommand = " ".join(confirmnew_words)

        await ctx.send(f"Created preset command {name} with command {confirmcommand}! :D")

    @commands.command(name="removepreset")
    async def removepreset(self, ctx, name):
        presets = self.presets.data
        removed = presets["presets"].pop(name, None)

        if removed is not None:
            self.presets.save()

            await ctx.send(f"Removed preset command {name}! :3")
        else:
            await ctx.send(f"No preset command {name} to remove! :0")

    @commands.command(name="usepreset")
    async def usepreset(self, ctx, *, name):
        presets = self.presets.data
        prefix = self.config.get("prefix")
        command = presets["presets"].get(name)

        if command is None:
            await ctx.send(f"Sorry but prefix {name} has no command... ;w;")
            return

        words = command.split()
        new_words = []

        for w in words:
            if w.startswith("X"):
                new_words.append(prefix + w[1:])
            else:
                new_words.append(w)

        fcommand = " ".join(new_words)

        await self.chain.callback(self, ctx, raw=fcommand)

    @commands.command(name="listpresets")
    async def listpresets(self, ctx):
        presets = list(self.presets.data["presets"].items())
        prefix = self.config.get("prefix")

        if not presets:
            await ctx.send("No presets found! :3")
            return

        page = 0
        page_size = 5

        def format_command(cmd, prefix):
            words = cmd.split()
            new_words = []
            for w in words:
                if w.startswith("X"):
                    new_words.append(prefix + w[1:])
                else:
                    new_words.append(w)
            return " ".join(new_words)

        def get_page_slice(page):
            start_index = page * page_size
            end_index = start_index + page_size
            return presets[start_index:end_index], start_index

        def format_page(page_items, start_index):
            lines = []
            start = start_index

            for i, (name, cmd) in enumerate(page_items, start=start + 1):
                display_cmd = format_command(cmd, prefix)
                lines.append(f"{i}. {name} → {display_cmd}")

            return lines

        page_items, start_index = get_page_slice(page)
        lines = format_page(page_items, start_index)

        message = await ctx.send(
            "**Presets:**\n" + "\n".join(lines)
        )

        await message.add_reaction("◀️")
        await message.add_reaction("▶️")

        while True:
            def check(reaction, user):
                return (
                        user == ctx.author and
                        reaction.message.id == message.id and
                        str(reaction.emoji) in ["◀️", "▶️"]
                )

            try:
                reaction, user = await self.bot.wait_for(
                    "reaction_add",
                    timeout=60.0,
                    check=check
                )
            except asyncio.TimeoutError:
                break  

            emoji = str(reaction.emoji)

            if emoji == "▶️":
                max_page = (len(presets) - 1) // page_size
                if page < max_page:
                    page += 1

            elif emoji == "◀️":
                if page > 0:
                    page -= 1

            page_items, start_index = get_page_slice(page)
            lines = format_page(page_items, start_index)

            await message.edit(
                content="**Presets:**\n" + "\n".join(lines)
            )

            await message.remove_reaction(reaction.emoji, user)

    @commands.command(name="stats")
    async def stats(self, ctx):

        
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_cores = psutil.cpu_count()

        mem = psutil.virtual_memory()
        ram_used = mem.used / (1024 ** 3)
        ram_total = mem.total / (1024 ** 3)
        ram_percent = mem.percent

        process = psutil.Process(os.getpid())
        bot_mem = process.memory_info().rss / (1024 ** 2)

        uptime_seconds = time.time() - psutil.boot_time()
        uptime_hours = uptime_seconds // 3600

        msg = (
            f"**System Stats**\n\n"
            f"CPU Usage: {cpu_percent}% ({cpu_cores} cores)\n"
            f"RAM Usage: {ram_used:.2f} / {ram_total:.2f} GB ({ram_percent}%)\n"
            f"Bot Memory: {bot_mem:.2f} MB\n"
            f"Hardware uptime: {uptime_hours:.0f} hours\n"
            f"OS: {platform.system()} {platform.release()}"
        )

        await ctx.send(msg)



