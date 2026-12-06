class Windows:
    def __init__(self,width):
        self.width, self.mark, self.groups = width, None, {}

    def ingest(self,eid,key,ts,value):
        if self.mark is not None and ts < self.mark:
            return False
        start = int(ts/self.width)*self.width
        count,total = self.groups.get((start,key),(0,0))
        self.groups[start,key] = count+1,total+value
        return True

    def advance(self,mark):
        self.mark=mark
        out=[]
        for (s,k),(n,total) in list(self.groups.items()):
            if s+self.width < mark:
                out.append((s,k,n,total))
                del self.groups[s,k]
        return out

    def snapshot(self):
        return {"width":self.width,"mark":self.mark}

    @classmethod
    def restore(cls,data):
        w=cls(data["width"])
        w.mark=data["mark"]
        return w
