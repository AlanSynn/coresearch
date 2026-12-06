class PairStats:
    def __init__(self):
        self.n = 0
        self.sums = [0.] * 5

    def add(self, x, y, weight=1):
        self.n += weight
        for i,v in enumerate((x,y,x*x,y*y,x*y)):
            self.sums[i] += v*weight

    def merge(self, other):
        self.n += other.n
        self.sums = [a+b for a,b in zip(self.sums,other.sums)]

    def result(self, ddof=1):
        if self.n == 0:
            return (0,None,None,None,None,None)
        x,y,xx,yy,xy = self.sums
        n = self.n
        d = n-ddof
        return (n,x/n,y/n,(xx-x*x/n)/d,(yy-y*y/n)/d,(xy-x*y/n)/d)
