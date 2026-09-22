import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from zutil import getFileList


def test_get_file_list(tmp_path):
    # create directory structure
    d1 = tmp_path / 'dir'
    d1.mkdir()
    (d1 / 'file1.txt').write_text('a')
    (d1 / 'file2.log').write_text('b')
    (tmp_path / 'root.txt').write_text('c')

    files = set(getFileList(tmp_path, 'txt'))
    expected = {str(d1 / 'file1.txt'), str(tmp_path / 'root.txt')}
    assert files == expected
