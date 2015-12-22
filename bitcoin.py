#!/usr/bin/env python

def chart(*args):
    import pygal
    line_chart = pygal.Line(show_dots=False)
    for set in args:
        line_chart.add('', set)
    line_chart.render_to_file('chart.svg')


def ema(data, window):
    ema = []
    alfa = 2 / (window + 1)
    for i in range(0, window):
        ema.append(0)
    for i in range(window, len(data)):
        licznik = 0
        mianownik = 0
        for j in range(0, window):
            licznik += data[i - j] * pow(1 - alfa, j)
            mianownik += pow(1 - alfa, j)
        ema.append(licznik / mianownik)
    return ema


if __name__ == '__main__':
    from json import loads
    from urllib import request

    values = []
    for obj in loads(str(request.urlopen(
            "https://blockchain.info/pl/charts/market-price?showDataPoints=false&timespan=1year&show_header=true&daysAverageString=1&scale=0&format=json&address=").read(),
                         'UTF-8'))['values']:
        values.append(obj['y'])
    raw_data = values[15:]
    ema5 = ema(values, 5)[15:]
    ema15 = ema(values, 15)[15:]
    chart(raw_data, ema5, ema15)
    dol = 1000
    btc = 5
    for i in range(1, len(raw_data)):
        if (ema5[i] > ema15[i]) != (ema5[i - 1] > ema15[i - 1]):
            if ema5[i] > ema15[i]:
                btc = btc + dol / raw_data[i]
                dol = 0
            elif ema5[i] < ema15[i]:
                dol = dol + btc * raw_data[i]
                btc = 0
    print(dol, btc)
