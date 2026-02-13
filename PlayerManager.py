from Player import MusicPlayer  

players = {}  

def get_player(guild, config):  
    player = players.get(guild.id)  

    if player is None:  
        player = MusicPlayer(  
            voice_client=None,  
            queue=None,  
            config=config  
        )
        players[guild.id] = player  

    return player  
