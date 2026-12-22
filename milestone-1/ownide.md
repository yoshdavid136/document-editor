Simple Document Editor

Name: David Allen

How to Run
Make sure Python 3 is installed.
Open a terminal in the folder with ownide.py.
Run python3 ownide.py

Challenges

Remembering which file is open. My functions needed to share the path of the current file. I stored it in a variable called current_file and used global in the functions that change it. An empty string means the file hasn't been saved yet, so Save asks for a file name the first time.

Checking for unsaved changes. I used the text box's edit_modified() to see if the text had changed. I had to reset it with edit_modified(False) after saving, opening, or starting a new file, or the program would keep asking to save.

Handling Cancel. If the user clicked Cancel in the save dialog, the program would still close and lose their work. I fixed this by having write_to_file() return True or False, so the program only continues if the save actually worked. I also used root.protocol("WM_DELETE_WINDOW", exit_program) so the X button asks to save too.

Extra newline when saving. Tkinter adds a newline to the end of the text, so every save added a blank line. Using "end-1c" instead of tk.END fixed it.