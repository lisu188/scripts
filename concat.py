from zutil import getFileList
import os

def main():
    # Hardcoded parameters
    DIRECTORY = "C:\\Users\\andrz\\git\\spotify-web-api-demo\\src"  # Replace with the actual directory path
    EXTENSIONS = ["kt","css","html","js"]  # Replace or add more extensions as needed
    OUTPUT_FILE = "spotify-web-api-demo.txt"

    # Collect all matching files (this likely returns absolute paths)
    file_list = list(getFileList(DIRECTORY, *EXTENSIONS))

    # Sort the file list if desired
    file_list = sorted(file_list)

    # Concatenate the files into one output file
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        for file_path in file_list:
            # Compute relative path to DIRECTORY
            relative_path = os.path.relpath(file_path, DIRECTORY)

            # Write the relative file path as a header
            out.write(f"=== File: {relative_path} ===\n")

            # Write the file's content
            with open(file_path, "r", encoding="utf-8") as infile:
                contents = infile.read()
                out.write(contents)

            # Add some spacing or separator after each file’s content
            out.write("\n\n")

    print(f"Concatenation complete. Output written to '{OUTPUT_FILE}'.")

if __name__ == "__main__":
    main()
