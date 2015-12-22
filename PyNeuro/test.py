from math import log
from multiprocessing import Pool
from tkinter import Tk, Canvas

from neuro import *

try:
    from pygal import Line
except:
    pass


def getBit(n, k):
    return (n & (1 << k)) >> k


DENSITY = 10
TIMEOUT = 25
height = width = 500


class BinaryConverter:
    alfa = 0.2
    beta = 1
    eta = 0.8

    def __init__(self, struct, range):
        self.range = range
        self.struct = struct

    def prepare(self, neuro):
        for i in range(self.range):
            IN = [0] * self.range
            IN[i] = 1
            OUT = [0] * self.range
            for j in range(i + 1):
                OUT[j] = 1
            neuro.teachers.append(Teacher(IN, OUT))

    def __call__(self, iterations):
        neuro = Neuro(self.struct, self.alfa, self.beta, self.eta)
        self.prepare(neuro)
        erms = []
        erms.append(neuro.ERMS())
        for i in range(100):
            neuro.teach(iterations // 100)
            erms.append(neuro.ERMS())
        if True or neuro.ERMS() < 0.01:
            line_chart = Line(logarithmic=True)
            line_chart.title = 'ERMS'
            line_chart.add('ERMS', erms)
            line_chart.render_to_file(
                    "graph/" + "erms" + str(neuro.ERMS()) + "_" + str(self.alfa) + "_" + str(self.beta) + "_" + str(
                            self.eta) + ".svg")
        for teacher in sorted(neuro.teachers, key=lambda x: x.In.index(1)):
            def scale(x):
                if x > 0.8:
                    return 1
                if x < 0.2:
                    return 0
                return 0.5

            print(teacher.In.index(1), list(map(scale, neuro.use(teacher.In))))


class BinaryConverter2(BinaryConverter):
    def prepare(self, neuro):
        for i in range(self.range):
            IN = [0] * self.range
            IN[i] = 1
            OUT = [0] * int(log(self.range, 2))
            for j in range(len(OUT)):
                OUT[j] = getBit(i, j)
            OUT.reverse()
            neuro.teachers.append(Teacher(IN, OUT))


def guiNand(none):
    neuro = Neuro([2, 16, 16, 1], alfa=0.2)
    neuro.teachers.append(Teacher([1, 1], [0]))
    neuro.teachers.append(Teacher([1, 0], [1]))
    neuro.teachers.append(Teacher([0, 1], [1]))
    neuro.teachers.append(Teacher([0, 0], [0]))

    window = Tk()
    canvas = Canvas(window, width=width, height=height, bg="#000000")
    canvas.pack()
    canvas.create_image((width, height), state="normal")

    def iterate():
        neuro.teach(1000)
        window.after(TIMEOUT, callback)

    def callback():
        canvas.delete()
        canvas.create_image((width, height), state="normal")
        print(neuro.ERMS())
        for i in range(DENSITY):
            for j in range(DENSITY):
                x = i / DENSITY
                y = j / DENSITY
                useValue = neuro.use([x, y])[0]
                value = (255 * useValue) // 1
                if value < 255 / 2:
                    textColor = '#%02x%02x%02x' % (255, 255, 255)
                else:
                    textColor = '#%02x%02x%02x' % (0, 0, 0)
                color = '#%02x%02x%02x' % (value, value, value)
                canvas.create_rectangle(i * width / DENSITY, j * height / DENSITY, (i + 1) * width / DENSITY,
                                        (j + 1) * height / DENSITY, fill=color)
                canvas.create_text((i + 1 / 2) * width / DENSITY, (j + 1 / 2) * height / DENSITY, fill=textColor,
                                   text=str(int(useValue * 100)))
        window.after(TIMEOUT, iterate)

    window.after(TIMEOUT, callback)
    window.mainloop()


if __name__ == '__main__':
    # guiNand()
    pool = Pool(5)
    # conv=BinaryConverter2(struct=[64,int(sqrt(64*8)),6],range=64)
    pool.map_async(guiNand, [1, 1, 1, 1, 1])
    pool.close()
    pool.join()
