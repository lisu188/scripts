#!/usr/local/bin/python3
from multiprocessing import Pool
from subprocess import Popen, PIPE

SSH_PASS = ["/usr/bin/sshpass"]
SSH = ["/bin/ssh"]
PING = ["/bin/ping"]

IP_START = "192.168.0."


def check(no):
    ip = IP_START + str(no)
    if Popen(PING + ["-c", "3", "-W", "1"] + [ip], stdout=PIPE, stderr=PIPE).wait() == 0:
        if Popen(SSH_PASS + ['-p', 'raspberry', 'ssh', '-o', ' ConnectTimeout=1', 'pi@' + ip, 'exit 0'], stdout=PIPE,
                 stderr=PIPE).wait() == 0:
            print(ip)


if __name__ == "__main__":
    with Pool(256) as pool:
        pool.map(check, range(0, 256))
