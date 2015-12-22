import base64
import math
import zlib
from tkinter import Tk, Canvas

import jsonpickle

jsonpickle.set_encoder_options('simplejson', sort_keys=True, indent=4, compactly=False)

EXPLORED_OFFSET = 53
PLAYERS_OFFSET = 140044
UNITS_OFFSET = 147190
MAP_INFO = 147174
PLAYER_SIZE = 1423
STACK_SIZE = 725
UNIT_SIZE = 31


def bits(bytes):
    for b in bytes:
        for i in reversed(range(8)):
            yield (b >> i) & 1


class Player:
    def __init__(self, id=-1, stream=None):
        self.name = stream[PLAYERS_OFFSET + id * PLAYER_SIZE:PLAYERS_OFFSET + id * PLAYER_SIZE + 10].decode("utf-8")

    def save(self, id, stream):
        namearr = bytearray(self.name, "utf-8")
        for i in range(10):
            stream[PLAYERS_OFFSET + id * PLAYER_SIZE + i] = namearr[i]
        return


class Stack:
    def __init__(self, id=-1, stream=None):
        if id == -1:
            self.pos = [0, 0]
            self.player = 0
            self.dir = 0
            self.units = []
            return
        self.stream = base64.b64encode(
                zlib.compress(stream[UNITS_OFFSET + id * STACK_SIZE:UNITS_OFFSET + (id + 1) * STACK_SIZE])).decode(
            "utf-8")
        self.pos = [stream[UNITS_OFFSET + id * STACK_SIZE], stream[UNITS_OFFSET + id * STACK_SIZE + 2]]
        self.player = stream[UNITS_OFFSET + id * STACK_SIZE + 4]
        self.dir = stream[UNITS_OFFSET + id * STACK_SIZE + 5]
        self.units = []
        for i in range(10):
            unit = Unit(stackid=id, id=i, stream=stream)
            if unit.type == 255:
                break
            self.units.append(unit)

    def save(self, id, stream):
        stream[UNITS_OFFSET + id * STACK_SIZE] = self.pos[0]
        stream[UNITS_OFFSET + id * STACK_SIZE + 2] = self.pos[1]
        stream[UNITS_OFFSET + id * STACK_SIZE + 4] = self.player
        stream[UNITS_OFFSET + id * STACK_SIZE + 5] = self.dir
        for i in range(10):
            if i < len(self.units):
                unit = self.units[i]
            else:
                unit = Unit()
            unit.save(id, i, stream)

    def getDecodedStream(self):
        return bytearray(zlib.decompress(base64.b64decode(self.stream)))


class Unit:
    def __init__(self, stackid=-1, id=-1, stream=None):
        if id == -1:
            self.type = 255
            self.subtype = 255;
            self.move = 0
            self.health = 0
            self.shout = 0
            self.morale = 0
            self.exp = 0
            return
        self.stream = base64.b64encode(zlib.compress(stream[
                                                     UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE:UNITS_OFFSET + stackid * STACK_SIZE + 6 + (
                                                                                                                                                            id + 1) * UNIT_SIZE])).decode(
                "utf-8")
        self.type = stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE]
        self.subtype = stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 1]
        self.move = stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 8]
        self.health = stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 9]
        self.shout = stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 10]
        self.morale = stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 11]
        self.exp = stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 12]

    def save(self, stackid, id, stream):
        stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE] = self.type
        stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 1] = self.subtype
        stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 8] = self.move
        stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 9] = self.health
        stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 10] = self.shout
        stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 11] = self.morale
        stream[UNITS_OFFSET + stackid * STACK_SIZE + 6 + id * UNIT_SIZE + 12] = self.exp

    def getDecodedStream(self):
        return bytearray(zlib.decompress(base64.b64decode(self.stream)))


class Game:
    def __init__(self, stream):
        self.stream = base64.b64encode(zlib.compress(stream)).decode("utf-8")
        self.name = stream[0:16].decode("utf-8")
        self.mapInfo = stream[MAP_INFO]
        self.tiles = {}
        for i in range(10000):
            tile = Tile(i, stream)
            if tile.type == 65535:
                continue
            self.tiles[i] = tile
        self.x = stream[140016]
        self.y = stream[140020]
        self.players = []
        for i in range(5):
            self.players.append(Player(i, stream))
        self.stacks = []
        for i in range(500):
            stack = Stack(id=i, stream=stream);
            if len(stack.units) == 0:
                break
            self.stacks.append(stack);

    def getDecodedStream(self):
        return bytearray(zlib.decompress(base64.b64decode(self.stream)))

    def saveJson(self, file):
        with open(file, 'w') as output:
            output.write(jsonpickle.encode(self, keys=True))

    def save(self, file):
        stream = self.getDecodedStream()
        namearr = bytearray(self.name, "utf-8")
        stream[MAP_INFO] = self.mapInfo
        stream[140016] = self.x
        stream[140020] = self.y
        for i in range(16):
            stream[i] = namearr[i]
        for playerid in range(5):
            playerExploredOffset = PLAYERS_OFFSET + playerid * PLAYER_SIZE + EXPLORED_OFFSET
            for i in range(1300):
                stream[playerExploredOffset + i] = 0
        for i in range(10000):
            tile = self.tiles.get(i)
            if tile == None:
                continue
            tile.save(id=i, stream=stream)
        for player in self.players:
            player.save(id=self.players.index(player), stream=stream)
        for i in range(500):
            if i < len(self.stacks):
                stack = self.stacks[i]
            else:
                stack = Stack()
            stack.save(i, stream=stream)
        with open(file, 'wb') as output:
            output.write(stream)
            output.close()

    def getStackAt(self, x, y):
        for stack in self.stacks:
            if stack.pos[0] == x and stack.pos[1] == y:
                return stack
        return None

    def showMap(self):
        window = Tk()
        canvas = Canvas(window, width=self.x * 5, height=self.y * 5, bg="#000000")
        canvas.pack()
        canvas.create_image((self.x * 5, self.y * 5), state="normal")
        for i in self.tiles:
            tile = self.tiles[i]
            value = tile.type // 256
            color = '#%02x%02x%02x' % (value, value, value)
            y = int(i) % 100
            x = math.floor(int(i) / 100)
            canvas.create_rectangle(x * 5, y * 5, (x + 1) * 5, (y + 1) * 5, fill=color)

    def getTileAt(self, x, y):
        return self.tiles[y + x * 100]

    def showMapFor(self, playerid):
        for tile in self.tiles:
            if not playerid in self.tiles[tile].explored:
                self.tiles[tile].explored.append(playerid)


class Tile:
    def __init__(self, id, stream):
        self.stream = base64.b64encode(zlib.compress(stream[16 + id * 14:16 + (id + 1) * 14])).decode("utf-8")
        self.explored = []
        self.type = 256 * stream[16 + id * 14] + stream[16 + id * 14 + 1]
        self.object = 256 * stream[16 + id * 14 + 2] + stream[16 + id * 14 + 3]
        for playerid in range(5):
            playerExploredOffset = PLAYERS_OFFSET + playerid * PLAYER_SIZE + EXPLORED_OFFSET
            batchNumber = id // 100
            tileIndex = id % 100
            byteNumber = math.floor(tileIndex / 8)
            bitNumber = tileIndex % 8
            byte = stream[playerExploredOffset + batchNumber * 13 + byteNumber]
            bit = (byte >> (bitNumber)) & 1
            if bit:
                self.explored.append(playerid)

    def save(self, id, stream):
        for playerid in range(5):
            if playerid in self.explored:
                playerExploredOffset = PLAYERS_OFFSET + playerid * PLAYER_SIZE + EXPLORED_OFFSET
                batchNumber = id // 100
                tileIndex = id % 100
                byteNumber = tileIndex // 8
                bitNumber = tileIndex % 8
                stream[playerExploredOffset + batchNumber * 13 + byteNumber] += 2 ** bitNumber
        stream[16 + id * 14] = self.type // 256
        stream[16 + id * 14 + 1] = self.type % 256
        stream[16 + id * 14 + 2] = self.object // 256
        stream[16 + id * 14 + 3] = self.object % 256

    def getDecodedStream(self):
        return bytearray(zlib.decompress(base64.b64decode(self.stream)))


def load(file):
    with open(file, "rb") as file:
        return Game(bytearray(file.read()))


def loadJson(file):
    with open(file, "r") as file:
        return jsonpickle.decode(file.read(), keys=True)


GAME = load("C:\\Users\\Andrzej\\Documents\\Gry\\Clash\\LONGSOFT\\CLASH\\SAVE\\0.dat")
