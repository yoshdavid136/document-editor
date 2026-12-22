# Simple Document Editor
# Run with: python3 editor.py

from abc import ABC, abstractmethod
import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox

FILE_TYPES = [("Text Files", "*.txt"), ("Markdown Files", "*.md"), ("All Files", "*.*")]


# --- Themes (Abstract Factory) ---
# Each theme factory makes a text area style and a menu style that go together.

class TextAreaStyle:
    def __init__(self, background, foreground, font):
        self.background = background
        self.foreground = foreground
        self.font = font

    def apply(self, text_area):
        text_area.config(bg=self.background, fg=self.foreground,
                         insertbackground=self.foreground, font=self.font)


class MenuStyle:
    def __init__(self, background, foreground):
        self.background = background
        self.foreground = foreground

    def apply(self, menu):
        menu.config(bg=self.background, fg=self.foreground)
        # color the dropdown menus too
        for submenu in menu.winfo_children():
            self.apply(submenu)


class ThemeFactory(ABC):
    @abstractmethod
    def create_text_area_style(self):
        pass

    @abstractmethod
    def create_menu_style(self):
        pass


class LightThemeFactory(ThemeFactory):
    def create_text_area_style(self):
        return TextAreaStyle("white", "black", ("Helvetica", 14))

    def create_menu_style(self):
        return MenuStyle("white", "black")


class DarkThemeFactory(ThemeFactory):
    def create_text_area_style(self):
        return TextAreaStyle("#1e1e1e", "white", ("Menlo", 14))

    def create_menu_style(self):
        return MenuStyle("#2d2d2d", "white")


# --- Documents (Factory Method) ---
# create_document() is the factory method. Each creator subclass
# decides which kind of document to make.

class UnsupportedFileError(Exception):
    pass


class Document(ABC):
    extension = ""

    def __init__(self, file_path=""):
        self.file_path = file_path  # empty means it hasn't been saved yet

    def get_name(self):
        if self.file_path == "":
            return "Untitled"
        return os.path.basename(self.file_path)

    def read(self):
        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                return file.read()
        except UnicodeDecodeError:
            # images, pdfs, etc. can't be read as text
            raise UnsupportedFileError(f"{self.get_name()} isn't a UTF-8 text file.")

    def write(self, text):
        with open(self.file_path, "w", encoding="utf-8") as file:
            file.write(text)

    @abstractmethod
    def highlight(self, view):
        pass


class PlainTextDocument(Document):
    extension = ".txt"

    def highlight(self, view):
        view.clear_tag("heading")  # plain text has no highlighting


class MarkdownDocument(Document):
    extension = ".md"

    def highlight(self, view):
        # makes lines that start with # big and bold
        view.clear_tag("heading")
        text = view.get_text()
        for match in re.finditer(r"^#+ .*$", text, re.MULTILINE):
            view.add_tag("heading", match.start(), match.end())


class DocumentCreator(ABC):
    @abstractmethod
    def create_document(self, file_path=""):
        pass

    def open_document(self, file_path):
        document = self.create_document(file_path)
        return document, document.read()


class PlainTextCreator(DocumentCreator):
    def create_document(self, file_path=""):
        return PlainTextDocument(file_path)


class MarkdownCreator(DocumentCreator):
    def create_document(self, file_path=""):
        return MarkdownDocument(file_path)


def get_creator(file_path):
    # .md files get markdown, everything else is plain text
    if file_path.lower().endswith(".md"):
        return MarkdownCreator()
    return PlainTextCreator()


# --- Events (Observer) ---
# When something changes, notify() calls every function that subscribed to it.

class EditorEvents:
    def __init__(self):
        self.observers = {}

    def subscribe(self, event_name, function):
        if event_name not in self.observers:
            self.observers[event_name] = []
        self.observers[event_name].append(function)

    def notify(self, event_name, data):
        if event_name in self.observers:
            for function in self.observers[event_name]:
                function(data)


# --- Document Manager (Facade) ---
# The editor only calls new_document(), open_document(), and save_document().
# This class handles the creators, the file errors, and the unsaved changes.

class DocumentManager:
    def __init__(self, events):
        self.events = events
        self.document = PlainTextCreator().create_document()
        self.saved_text = ""

    def has_unsaved_changes(self, current_text):
        return current_text != self.saved_text

    def new_document(self, creator):
        self.set_document(creator.create_document(), "")

    def open_document(self, file_path):
        """Opens a file and returns its text. Raises an error if it can't be opened."""
        document, text = get_creator(file_path).open_document(file_path)
        self.set_document(document, text)
        return text

    def save_document(self, text, file_path=""):
        """Saves the text. file_path is only given when the file hasn't been saved yet."""
        if file_path == "":
            document = self.document
        else:
            # saving as .md should make it a markdown document
            document = get_creator(file_path).create_document(file_path)

        document.write(text)
        self.set_document(document, text)  # only switch after the save worked

    def set_document(self, document, text):
        self.document = document
        self.saved_text = text
        self.events.notify("document_changed", document)


# --- Search (Strategy) ---
# Each search mode makes its regex pattern a different way.
# The Find & Replace window uses whichever one is picked.

class SearchStrategy:
    def make_pattern(self, search_text):
        pass  # each search mode does this differently

    def find_all(self, text, search_text):
        """Returns a list of (start, end) positions for every match."""
        matches = []
        if search_text == "":
            return matches
        pattern = self.make_pattern(search_text)
        for match in pattern.finditer(text):
            if match.start() != match.end():  # skip empty matches
                matches.append((match.start(), match.end()))
        return matches

    def replace_all(self, text, search_text, replace_text):
        if search_text == "":
            return text
        pattern = self.make_pattern(search_text)
        return pattern.sub(replace_text, text)


class PlainSearch(SearchStrategy):
    def make_pattern(self, search_text):
        # re.escape makes characters like . and * normal characters
        return re.compile(re.escape(search_text), re.IGNORECASE)


class WholeWordSearch(SearchStrategy):
    def make_pattern(self, search_text):
        # \b means a word boundary, so "cat" won't match "category"
        return re.compile(r"\b" + re.escape(search_text) + r"\b", re.IGNORECASE)


class RegexSearch(SearchStrategy):
    def make_pattern(self, search_text):
        return re.compile(search_text, re.MULTILINE)  # raises re.error if invalid


# --- Menu Bar (Builder) ---
# Adds menus and commands one step at a time, then build() puts it on the window.

class MenuBarBuilder:
    def __init__(self, root, text_area):
        self.root = root
        self.text_area = text_area
        self.menu_bar = tk.Menu(root)
        self.current_menu = None
        self.current_submenu = None

    def add_menu(self, label):
        self.current_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label=label, menu=self.current_menu)
        self.current_submenu = None

    def add_submenu(self, label):
        self.current_submenu = tk.Menu(self.current_menu, tearoff=0)
        self.current_menu.add_cascade(label=label, menu=self.current_submenu)

    def end_submenu(self):
        self.current_submenu = None

    def add_command(self, label, command, shortcut=None, key=None):
        # goes in the submenu if one is open
        menu = self.current_submenu or self.current_menu
        menu.add_command(label=label, command=command, accelerator=shortcut)
        if key:
            self.root.bind(key, lambda event: self.run_shortcut(command))
            # the text box has its own Ctrl+O that adds a new line, so bind it here too
            self.text_area.bind(key, lambda event: self.run_shortcut(command))

    def run_shortcut(self, command):
        command()
        return "break"  # Prevent default Tkinter keybinds from firing

    def add_separator(self):
        self.current_menu.add_separator()

    def build(self):
        self.root.config(menu=self.menu_bar)
        return self.menu_bar


# --- Text Area (Adapter) ---
# The documents and search use normal string positions, but Tkinter wants
# positions like "1.0 + 25 chars". This converts between them.

class TextAreaAdapter:
    def __init__(self, text_widget):
        self.widget = text_widget

    def to_tk_index(self, position):
        return f"1.0 + {position} chars"

    def get_text(self):
        return self.widget.get("1.0", "end-1c")

    def set_text(self, text):
        self.widget.delete(1.0, tk.END)
        self.widget.insert(1.0, text)

    def get_cursor(self):
        return len(self.widget.get("1.0", "insert"))

    def add_tag(self, tag_name, start, end):
        self.widget.tag_add(tag_name, self.to_tk_index(start), self.to_tk_index(end))

    def clear_tag(self, tag_name):
        self.widget.tag_remove(tag_name, "1.0", tk.END)

    def select(self, start, end):
        self.clear_tag("sel")
        self.add_tag("sel", start, end)
        self.widget.mark_set("insert", self.to_tk_index(end))
        self.widget.see(self.to_tk_index(start))


# --- Status Bar ---
# Shows the word count and document type. It's an observer.

class StatusBar(tk.Label):
    def __init__(self, root):
        super().__init__(root, anchor="e", padx=6)
        self.word_count = 0
        self.document_type = "Plain Text"
        self.update_label()

    def update_word_count(self, text):
        self.word_count = len(text.split())
        self.update_label()

    def update_document_type(self, document):
        if document.extension == ".md":
            self.document_type = "Markdown"
        else:
            self.document_type = "Plain Text"
        self.update_label()

    def update_label(self):
        self.config(text=f"{self.word_count} words  |  {self.document_type}")


# --- Find & Replace (new feature) ---

class FindReplaceDialog(tk.Toplevel):
    def __init__(self, root, view):
        super().__init__(root)
        self.title("Find & Replace")
        self.view = view
        self.strategies = [PlainSearch(), WholeWordSearch(), RegexSearch()]

        self.find_text = tk.StringVar()
        self.replace_text = tk.StringVar()
        self.mode = tk.IntVar(value=0)  # which strategy is picked

        tk.Label(self, text="Find:").grid(row=0, column=0, padx=5, pady=5)
        tk.Entry(self, textvariable=self.find_text).grid(row=0, column=1, columnspan=3, padx=5)
        tk.Label(self, text="Replace:").grid(row=1, column=0, padx=5, pady=5)
        tk.Entry(self, textvariable=self.replace_text).grid(row=1, column=1, columnspan=3, padx=5)

        tk.Radiobutton(self, text="Plain text", variable=self.mode, value=0).grid(row=2, column=1)
        tk.Radiobutton(self, text="Whole word", variable=self.mode, value=1).grid(row=2, column=2)
        tk.Radiobutton(self, text="Regex", variable=self.mode, value=2).grid(row=2, column=3)

        tk.Button(self, text="Find Next", command=self.find_next).grid(row=3, column=1, pady=5)
        tk.Button(self, text="Replace All", command=self.replace_all).grid(row=3, column=2, pady=5)

    def get_strategy(self):
        return self.strategies[self.mode.get()]

    def find_next(self):
        """Selects the next match after the cursor."""
        try:
            matches = self.get_strategy().find_all(self.view.get_text(), self.find_text.get())
        except re.error as e:
            messagebox.showerror("Invalid Search", f"Invalid regex: {e}", parent=self)
            return

        if len(matches) == 0:
            messagebox.showinfo("Find", "No matches found.", parent=self)
            return

        # go back to the top if there are no more matches after the cursor
        cursor = self.view.get_cursor()
        next_match = matches[0]
        for match in matches:
            if match[0] >= cursor:
                next_match = match
                break
        self.view.select(next_match[0], next_match[1])

    def replace_all(self):
        """Replaces every match."""
        try:
            new_text = self.get_strategy().replace_all(self.view.get_text(),
                                                       self.find_text.get(),
                                                       self.replace_text.get())
        except re.error as e:
            messagebox.showerror("Invalid Search", f"Invalid regex: {e}", parent=self)
            return
        self.view.set_text(new_text)


# --- Editor ---

class Editor:
    def __init__(self):
        self.root = tk.Tk()
        self.root.geometry("600x400")

        self.events = EditorEvents()
        self.files = DocumentManager(self.events)

        self.status_bar = StatusBar(self.root)
        self.status_bar.pack(side="bottom", fill="x")

        self.text_area = tk.Text(self.root, wrap="word", undo=True)
        self.text_area.pack(expand=1, fill="both")
        self.text_area.tag_config("heading", font=("Helvetica", 18, "bold"))
        self.text_area.focus_set()
        self.view = TextAreaAdapter(self.text_area)

        # these get called automatically when something changes
        self.events.subscribe("text_changed", self.status_bar.update_word_count)
        self.events.subscribe("text_changed", self.highlight_text)
        self.events.subscribe("document_changed", self.status_bar.update_document_type)
        self.events.subscribe("document_changed", self.update_title)

        # <<Modified>> fires when the text changes (typing, paste, undo, replace)
        self.text_area.bind("<<Modified>>", self.text_modified)

        self.make_menu_bar()
        self.apply_theme(LightThemeFactory())
        self.update_title(self.files.document)

        # Route the window's "X" close button to our safe exit function
        self.root.protocol("WM_DELETE_WINDOW", self.exit_program)

    def make_menu_bar(self):
        builder = MenuBarBuilder(self.root, self.text_area)

        builder.add_menu("File")
        builder.add_submenu("New")
        builder.add_command("Plain Text", self.new_plain_text, "Ctrl+N", "<Control-n>")
        builder.add_command("Markdown", self.new_markdown, "Ctrl+M", "<Control-m>")
        builder.end_submenu()
        builder.add_command("Open", self.open_file, "Ctrl+O", "<Control-o>")
        builder.add_command("Save", self.write_to_file, "Ctrl+S", "<Control-s>")
        builder.add_separator()
        builder.add_command("Exit", self.exit_program, "Ctrl+Q", "<Control-q>")

        builder.add_menu("Edit")
        builder.add_command("Find & Replace", self.open_find_replace, "Ctrl+F", "<Control-f>")

        builder.add_menu("View")
        builder.add_submenu("Theme")
        builder.add_command("Light", lambda: self.apply_theme(LightThemeFactory()))
        builder.add_command("Dark", lambda: self.apply_theme(DarkThemeFactory()))
        builder.end_submenu()

        self.menu_bar = builder.build()

    def apply_theme(self, theme):
        theme.create_text_area_style().apply(self.text_area)
        theme.create_menu_style().apply(self.menu_bar)

    # --- Helper Functions ---

    def text_modified(self, event):
        """Tells the observers that the text changed."""
        if self.text_area.edit_modified():
            self.text_area.edit_modified(False)  # reset it so it fires again next time
            self.events.notify("text_changed", self.view.get_text())

    def highlight_text(self, text):
        self.files.document.highlight(self.view)

    def update_title(self, document):
        self.root.title(document.get_name() + " - Simple Document Editor")

    def show_document(self, text=""):
        # put a new or opened document in the text area
        self.view.set_text(text)
        self.highlight_text(text)

    def check_unsaved_changes(self):
        """Checks for unsaved text and prompts the user to save if necessary."""
        if self.files.has_unsaved_changes(self.view.get_text()):
            answer = messagebox.askyesnocancel(
                "Unsaved Changes",
                "You have unsaved changes. Do you want to save them first?"
            )

            if answer is True:
                return self.write_to_file()
            elif answer is False:
                return True  # User explicitly discarded changes
            else:
                return False  # User canceled the action

        return True

    def write_to_file(self):
        """Saves the current text to disk. Returns True on success, False on failure/cancel."""
        file_path = ""
        if self.files.document.file_path == "":
            file_path = filedialog.asksaveasfilename(defaultextension=self.files.document.extension,
                                                     filetypes=FILE_TYPES)
            if not file_path:
                return False

        try:
            self.files.save_document(self.view.get_text(), file_path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")
            return False

        self.highlight_text(self.view.get_text())  # in case it's markdown now
        messagebox.showinfo("Saved", "File saved successfully!")
        return True

    # --- File Functions ---

    def new_plain_text(self):
        if self.check_unsaved_changes():
            self.files.new_document(PlainTextCreator())
            self.show_document()

    def new_markdown(self):
        if self.check_unsaved_changes():
            self.files.new_document(MarkdownCreator())
            self.show_document()

    def open_file(self):
        if not self.check_unsaved_changes():
            return

        file_path = filedialog.askopenfilename(filetypes=FILE_TYPES)
        if not file_path:
            return

        try:
            text = self.files.open_document(file_path)
            self.show_document(text)
        except UnsupportedFileError as e:
            messagebox.showerror("Can't Open File", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file: {e}")

    def open_find_replace(self):
        FindReplaceDialog(self.root, self.view)

    def exit_program(self):
        """Closes the application gracefully."""
        if self.check_unsaved_changes():
            self.root.destroy()


if __name__ == "__main__":
    editor = Editor()
    editor.root.mainloop()
