import json  
import discord  
from discord.ext import commands  

class Config:  
    def __init__(self, path="config.json"):  
        self.path = path  
        self.data = {}  
        self.load()  

    def load(self):  
        with open(self.path, "r") as f:  
            self.data = json.load(f)  

    def save(self):  
        with open(self.path, "w") as f:  
            json.dump(self.data, f, indent=2)  

    def get(self, key, default=None):  
        return self.data.get(key, default)  

    def set(self, key, value):  
        self.data[key] = value  
        self.save()  

class Presets:
    def __init__(self, path="presets.json"):
        self.path = path
        self.data = {}
        self.load()

    def load(self):
        with open(self.path, "r") as f:
            self.data = json.load(f)

    def save(self):
        with open(self.path, "w") as f:
            json.dump(self.data, f, indent=2)

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()

config = Config()  

presets = Presets()

intents = discord.Intents.default()  
intents.message_content = True  
intents.voice_states = True  

class MusicBot(commands.Bot):  
    async def setup_hook(self):  
        from Commands import MusicCommands  
        await self.add_cog(MusicCommands(self, config, presets))  

async def get_prefix(bot, message):
    return config.get("prefix")

bot = MusicBot(  
    command_prefix=get_prefix,
    intents=intents,  
    help_command=None  
)

@bot.event  
async def on_ready():  
    print(f"Logged in as {bot.user} ({bot.user.id})")  

bot.run(config.get("token"))  
