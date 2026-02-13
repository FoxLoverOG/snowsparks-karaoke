import random

class Track:  
    def __init__(self, title, duration, source, stream_url, requester):  
        self.title = title  
        self.duration = int(duration)  
        self.source = source  
        self.stream_url = stream_url  
        self.requester = requester  


class TrackQueue:  
    def __init__(self):  
        self.tracks = []  

    def add(self, track):  
        self.tracks.append(track)  

    def next(self):  
        if not self.tracks:  
            return None  
        return self.tracks.pop(0)  

    def is_empty(self):  
        return len(self.tracks) == 0  

    def list(self):  
        return list(self.tracks)  

    def remove(self, index):  
        if index < 0 or index >= len(self.tracks):  
            return None  
        return self.tracks.pop(index)  

    def shuffle(self):
        random.shuffle(self.tracks)
