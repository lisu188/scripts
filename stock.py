def get_stock(valor):
    from html.parser import HTMLParser
    class StockParser(HTMLParser):
        found=False
        stock=None
        def handle_starttag(self, tag, attrs):
            for attr in attrs:
                if attr[0]=='class' and attr[1]=='profilLast':
                     self.found=True
                     
        def handle_data(self, data):
            if self.found:
                self.found=False
                self.stock=float(data[:-10].replace(',','.'))
    from urllib import request
    parser=StockParser()
    parser.feed(str(request.urlopen("http://www.bankier.pl/inwestowanie/profile/quote.html?symbol="+valor).read()))
    return parser.stock
    
if __name__=='__main__':
    from sys import argv
    from json import loads
    data=loads(open(argv[1]).read())
    stocks=data['stocks']
    summary=data['free']
    start=data['start']
    print("Free Float:",summary)
    for val in stocks:
        stock_val=get_stock(val)
        stock_count=stocks[val]
        stock_total=stock_val*stock_count
        summary+=stock_total
        print(val,stock_count,stock_val,stock_total)
    print("Stock Total:",summary)
    print("Total Profit:",'%.2f'%((summary-start)/start*100)+"%")
    