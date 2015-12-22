#!/usr/bin/env python
""" generated source for module Neuro """
# package: com.andrisk.neuro
import math
from random import random, shuffle


class Teacher(object):
    """ generated source for class Teacher """

    def __init__(self, X, Y):
        """ generated source for method __init__ """
        self.In = X
        self.Out = Y


class Neuro(object):
    def __init__(self, tab, alfa=0.2, beta=1, eta=0.8):
        self.teachers = []
        self.test = []
        self.alfa = alfa
        self.beta = beta
        self.eta = eta
        self.struct = tab
        self.NW = len(self.struct)
        self.neuro = [[[0 for k in range(self.struct[i])] for j in range(self.struct[i + 1])] for i in
                      range(self.NW - 1)]
        self.prev = [[[0 for k in range(self.struct[i])] for j in range(self.struct[i + 1])] for i in
                     range(self.NW - 1)]
        self.diff = [[[0 for k in range(self.struct[i])] for j in range(self.struct[i + 1])] for i in
                     range(self.NW - 1)]
        for i in range(self.NW - 1):
            for j in range(self.struct[i + 1]):
                for k in range(self.struct[i]):
                    self.neuro[i][j][k] = self.prev[i][j][k] = ((random() - 0.5))

    def fcn(self, x):
        try:
            return ((1 / (1 + math.exp(-self.beta * x))))
        except OverflowError:
            if x < 0:
                return 0.01
            else:
                return 0.99

    def dfcn(self, x):
        y = [None] * len(x)
        i = 0
        while i < len(x):
            y[i] = (1 - x[i]) * x[i]
            i += 1
        return y

    def useCut(self, In, cut):
        Prev = In
        Out = In
        for i in range(len(self.struct) - cut - 1):
            Out = [0] * self.struct[i + 1]
            for j in range(self.struct[i + 1]):
                for k in range(self.struct[i]):
                    Out[j] += Prev[k] * self.neuro[i][j][k]
                Out[j] = self.fcn(Out[j])
            Prev = Out
        return Out

    def O(self, i):
        O = [None] * self.NW
        j = self.NW - 1
        while j >= 0:
            O[self.NW - 1 - j] = self.useCut(self.teachers[i].In, j)
            j -= 1
        return O

    def E(self, i):
        E = float()
        O = self.O(i)
        E = [None] * (self.NW - 1)
        E[self.NW - 2] = [None] * self.struct[self.NW - 1]
        for j in range(self.struct[self.NW - 1]):
            E[self.NW - 2][j] = self.teachers[i].Out[j] - O[self.NW - 1][j]
        E[self.NW - 2] = self.dfcn(E[self.NW - 2])
        for j in range(3, self.NW + 1):
            E[self.NW - j] = [None] * self.struct[self.NW - j + 1]
            for k in range(self.struct[self.NW - j + 1]):
                E[self.NW - j][k] = 0
            for k in range(self.struct[self.NW - j + 1]):
                for l in range(self.struct[self.NW - j + 2]):
                    var1 = E[self.NW - j + 1][l]
                    var2 = self.neuro[self.NW - j + 1][l][k]
                    E[self.NW - j][k] += var1 * var2
            for k in range(self.struct[self.NW - j + 1]):
                E[self.NW - j][k] *= self.dfcn(O[self.NW - j + 1])[k]
        return E

    def addTeacher(self, In, Out):
        if self.struct[0] != In.length:
            raise Exception("Wrong input array size")
        if self.struct[self.NW - 1] != Out.length:
            raise Exception("Wrong output array size")
        self.teachers.append(self.Teacher(In, Out))

    def addTest(self, In, Out):
        if self.struct[0] != In.length:
            raise Exception("Wrong input array size")
        if self.struct[self.NW - 1] != Out.length:
            raise Exception("Wrong output array size")
        self.test.append(self.Teacher(In, Out))

    def use(self, In):
        if self.struct[0] != len(In):
            raise Exception("Wrong input array size")
        Prev = In
        Out = None
        for i in range(len(self.struct) - 1):
            Out = [None] * self.struct[i + 1]
            for j in range(self.struct[i + 1]):
                Out[j] = 0
                for k in range(self.struct[i]):
                    Out[j] += Prev[k] * self.neuro[i][j][k]
                Out[j] = self.fcn(Out[j])
            Prev = Out
        return Out

    def teach(self, ite=-1, erms=0):
        if erms > 0:
            iters = 0;
            while (self.ERMS() > erms):
                if (iters == ite):
                    return False
                self.teach(ite=1)
                iters += 1
            return True
        if len(self.teachers) == 0:
            return
        E = []
        O = []
        for iter in range(ite):
            shuffle(self.teachers)
            for i in range(self.NW - 1):
                for j in range(self.struct[i + 1]):
                    for k in range(self.struct[i]):
                        self.diff[i][j][k] = self.neuro[i][j][k] - self.prev[i][j][k]
                        self.prev[i][j][k] = self.neuro[i][j][k]
            for i in range(len(self.teachers)):
                O = self.O(i)
                E = self.E(i)
                for j in range(self.NW - 1):
                    for k in range(self.struct[j + 1]):
                        for l in range(self.struct[j]):
                            self.neuro[j][k][l] += self.eta * E[j][k] * O[j][l] + self.alfa * self.diff[j][k][l] / len(
                                    self.teachers);

    def ERMS(self):
        ERMS = 0
        tmp = 0
        OutT = []
        OutN = []
        for i in range(len(self.teachers)):
            tmp = 0
            OutT = self.teachers[i].Out
            OutN = self.useCut(self.teachers[i].In, 0)
            for k in range(self.struct[self.NW - 1]):
                tmp += (math.pow(OutT[k] - OutN[k], 2))
            ERMS += (math.sqrt(tmp / self.struct[self.NW - 1]))
        ERMS = ERMS / len(self.teachers)
        return ERMS

    def TEST(self):
        ERMS = 0
        tmp = float()
        OutT = []
        OutN = []
        size = len(self.test)
        i = 0
        while i < size:
            tmp = 0
            OutT = self.test[i].Out
            OutN = self.useCut(self.test[i].In, 0)
            for k in range(self.struct[self.NW - 1]):
                tmp += (math.pow(OutT[k] - OutN[k], 2))
                k += 1
            ERMS += math.sqrt(tmp / self.struct[self.NW - 1])
            i += 1
        return (ERMS) / (size)
