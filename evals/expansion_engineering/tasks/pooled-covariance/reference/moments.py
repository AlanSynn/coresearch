import math


class PairStats:
    def __init__(self):
        self.n = 0
        self.x = self.y = self.xx = self.yy = self.xy = 0.0

    def _combine(self, n, x, y, xx, yy, xy):
        if n == 0:
            return
        if self.n == 0:
            self.n, self.x, self.y, self.xx, self.yy, self.xy = n, x, y, xx, yy, xy
            return
        total = self.n + n
        dx, dy = x-self.x, y-self.y
        cross = self.n*n/total
        self.xx += xx + dx*dx*cross
        self.yy += yy + dy*dy*cross
        self.xy += xy + dx*dy*cross
        self.x += dx * (n/total)
        self.y += dy * (n/total)
        self.n = total

    def add(self, x, y, weight=1):
        if type(weight) is not int or weight < 0 or not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("invalid measurement")
        self._combine(weight, x, y, 0.0, 0.0, 0.0)

    def merge(self, other):
        self._combine(other.n, other.x, other.y, other.xx, other.yy, other.xy)

    def result(self, ddof=1):
        if ddof not in (0, 1):
            raise ValueError("invalid ddof")
        if not self.n:
            return (0,None,None,None,None,None)
        d = self.n-ddof
        moments = tuple(m/d if d else None for m in (self.xx,self.yy,self.xy))
        return (self.n,self.x,self.y,*moments)
