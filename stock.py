#! /usr/bin/env python

def main():
    from sys import argv
    from json import loads
    from time import sleep
    data=loads(open('stock.json').read())
    stocks=data['stocks']

    
    current_values={}
    for val in stocks:
        current_values[val]=-1
        
    while True:
        do_print=False
        for val in stocks:
            stock_val=get_stock(val)
            if stock_val != current_values[val]:
                do_print=True
                current_values[val]=stock_val
                stock_count=stocks[val]
                stock_total=stock_val*stock_count
                print(val,stock_count,stock_val,stock_total)

        if do_print:
            summary=data['free']
            start=data['start']
            print()
            print("Free Float:",summary)
            for val in stocks:
                summary+=current_values[val]*stocks[val]
            print("Stock Total:",summary)
            print("Total Profit:",'%.2f'%((summary-start)/start*100)+"%")
            print()
        sleep(10)
    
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
    main()
    