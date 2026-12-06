class Windows:
    def __init__(self, width):
        if type(width) is not int or width <= 0:
            raise ValueError("invalid width")
        self.width = width
        self.mark = None
        self.events = {}
        self.groups = {}

    def ingest(self, eid, key, ts, value):
        start = ts // self.width * self.width
        if self.mark is not None and start + self.width <= self.mark:
            return False
        row = (key, ts, value)
        if eid in self.events:
            if self.events[eid] != row:
                raise ValueError("conflicting event")
            return False
        self.events[eid] = row
        n, total = self.groups.get((start,key),(0,0))
        self.groups[start,key] = n+1, total+value
        return True

    def advance(self, mark):
        if self.mark is not None and mark < self.mark:
            raise ValueError("watermark reversed")
        self.mark = mark
        ready = sorted(k for k in self.groups if k[0]+self.width <= mark)
        self.events = {eid: row for eid,row in self.events.items()
                       if (row[1]//self.width+1)*self.width > mark}
        return [(s,k,*self.groups.pop((s,k))) for s,k in ready]

    def snapshot(self):
        return dict(width=self.width,mark=self.mark,events=[[eid,*row] for eid,row in self.events.items()])

    @classmethod
    def restore(cls, data):
        obj = cls(data["width"])
        obj.mark = data["mark"]
        for row in data["events"]:
            obj.ingest(*row)
        return obj
