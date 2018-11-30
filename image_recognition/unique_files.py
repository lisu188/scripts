from label import get_file_list

from label import get_raw_file_name

if __name__ == '__main__':
    file_names = {}
    for file in get_file_list('/home/andrz/data', 'jpg', 'png', 'gif', 'webm'):
        raw_name = get_raw_file_name(file)
        if not raw_name in file_names:
            file_names[raw_name] = file
    print(len(file_names))
