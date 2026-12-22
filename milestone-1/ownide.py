
import tkinter as tk
from tkinter import filedialog, messagebox
 
FILE_TYPES = [("Text Files", "*.txt"), ("All Files", "*.*")]
 
root = tk.Tk()
root.title("Simple Document Editor")
root.geometry("600x400")
 
# Tracks the currently open file path; empty means it's a new, unsaved file
current_file = ""
 
text_area = tk.Text(root, wrap="word", undo=True)
text_area.pack(expand=1, fill="both")
text_area.focus_set()
 
# --- Helper Functions ---
 
def check_unsaved_changes():
    """Checks for unsaved text and prompts the user to save if necessary."""
    if text_area.edit_modified():
        answer = messagebox.askyesnocancel(
            "Unsaved Changes",
            "You have unsaved changes. Do you want to save them first?"
        )
        
        if answer is True:
            return write_to_file()
        elif answer is False:
            return True  # User explicitly discarded changes
        else:
            return False  # User canceled the action
            
    return True
 
def write_to_file():
    """Saves the current text to disk. Returns True on success, False on failure/cancel."""
    global current_file
 
    if current_file == "":
        file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=FILE_TYPES)
        if file_path:
            current_file = file_path
        else:
            return False 
            
    try:
        # Enforce UTF-8 encoding to prevent crashes with special characters
        with open(current_file, "w", encoding="utf-8") as file:
            file.write(text_area.get(1.0, "end-1c"))
            
        text_area.edit_modified(False)  # Reset the unsaved changes flag
        messagebox.showinfo("Saved", "File saved successfully!")
        return True 
        
    except Exception as e:
        messagebox.showerror("Error", f"Could not save file: {e}")
        return False

# --- File Functions ---

def new_file(event=None):
    """Clears the text area for a new document."""
    global current_file
 
    if check_unsaved_changes():
        text_area.delete(1.0, tk.END)
        current_file = ""
        text_area.edit_modified(False)  
 
    return "break"  # Prevent default Tkinter keybinds from firing
 
def open_file(event=None):
    """Opens an existing text file."""
    global current_file
 
    if check_unsaved_changes():
        file_path = filedialog.askopenfilename(filetypes=FILE_TYPES)
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as file:
                    content = file.read()
 
                text_area.delete(1.0, tk.END)
                text_area.insert(1.0, content)
                current_file = file_path
                text_area.edit_modified(False)  
            except Exception as e:
                messagebox.showerror("Error", f"Could not open file: {e}")
 
    return "break"
 
def save_file(event=None):
    """Menu and shortcut handler for saving."""
    write_to_file()
    return "break"
 
def exit_program(event=None):
    """Closes the application gracefully."""
    if check_unsaved_changes():
        root.destroy()
    return "break"
 
# Route the window's "X" close button to our safe exit function
root.protocol("WM_DELETE_WINDOW", exit_program)
 
# --- Menu and Shortcuts ---
 
menu_bar = tk.Menu(root)
file_menu = tk.Menu(menu_bar, tearoff=0)

file_menu.add_command(label="New", command=new_file, accelerator="Ctrl+N")
file_menu.add_command(label="Open", command=open_file, accelerator="Ctrl+O")
file_menu.add_command(label="Save", command=save_file, accelerator="Ctrl+S")
file_menu.add_separator() 
file_menu.add_command(label="Exit", command=exit_program, accelerator="Ctrl+Q")
 
menu_bar.add_cascade(label="File", menu=file_menu)
root.config(menu=menu_bar)
 
# Bind keyboard shortcuts directly to the functions 
root.bind("<Control-n>", new_file)
root.bind("<Control-o>", open_file)
root.bind("<Control-s>", save_file)
root.bind("<Control-q>", exit_program)
 
root.mainloop()