#!/usr/bin/python
import sys
import re
from zipfile import ZipFile
import zipfile
from fnmatch import fnmatch
from io import StringIO
import os
import shutil
import tempfile

def repack(zip1,zip2,name,changed):
    tempdir = tempfile.mkdtemp()
    try:
        tempname = os.path.join(tempdir,"tmp.jar")
        with zipfile.ZipFile(tempname, 'w',zipfile.ZIP_DEFLATED) as zipwrite:
            for item in set(zip2.entries()):
                if item in changed:
                    print("Writing: "+item)
                    zipwrite.writestr(item, zip1.read(item))
                else:
                    zipwrite.writestr(item, zip2.read(item))
        shutil.move(tempname, name)
    finally:
        shutil.rmtree(tempdir)
        
class DirWrapper():
    path=None
    def __init__(self,path):
        self.path=path

    def entries(self):
        for root, dirs, files in os.walk(self.path):
            for file in files:
                yield self.__relpath(os.path.join(root, file)).replace('\\','/')

    def read(self,path):
        return open(os.path.join(self.path,path),'rb').read()

    def __relpath(self,path):
        return os.path.relpath(path,os.path.commonprefix([self.path,path]))

class ZipWrapper():
    file=None
    def __init__(self,path):
        self.file=ZipFile(path, 'a')

    def entries(self):
        for entry in self.file.infolist():
            if not entry.filename.endswith('/'):
                yield entry.filename

    def read(self,path):
        return self.file.open(path).read()

def changed(zip1, zip2) :
    for filename in set(zip1.entries())&set(zip2.entries()):
        #if fnmatch(filename, "*.zip") or fnmatch(filename, "*.war") or fnmatch(filename, "*.jar") :
            #if entry1.file_size == entry2.file_size and entry1.CRC == entry2.CRC:
                #continue
            
            #for i in diffZips(ZipFile(StringIO(zip1.read(entry1))), ZipFile(StringIO(zip2.read(entry2)))):
                #yield i
                
        #for result in diffTextFiles( zip1.open(entry1), zip2.open(entry2)):
            #yield (filename,"LINE")+result

        if zip1.read(filename)!=zip2.read(filename):
            yield filename

def added(zip1, zip2) :
    return set(zip2.entries())-set(zip1.entries())

def deleted(zip1, zip2) :
    return set(zip1.entries())-set(zip2.entries())

def make_wrapper(path):
    if os.path.isdir(path):
        return DirWrapper(path)
    if zipfile.is_zipfile(path):
        return ZipWrapper(path)
            
def diff_text_files(file1, file2) :
    lineNo = 0
    while True :
        line1 = file1.readline().strip()
        line2 = file2.readline().strip()
        lineNo += 1
        if len(line1) == 0 and len(line2) == 0:
            break
        if line1 != line2:
            yield (lineNo, line1.decode("UTF-8"), line2.decode("UTF-8"))
        
if __name__ == "__main__":
    f1=make_wrapper(sys.argv[1])
    f2=make_wrapper(sys.argv[2])
    if len(sys.argv)==4 and sys.argv[3]=="--pack":
        repack(f1,f2,sys.argv[2],set(changed(f1,f2)))
    else:
        print("ADDED: ")
        for x in added(f1,f2): print("\t"+x)
        print("DELETED: ")
        for x in deleted(f1,f2): print("\t"+x)
        print("CHANGED: ")
        for x in changed(f1,f2): print("\t"+x)
