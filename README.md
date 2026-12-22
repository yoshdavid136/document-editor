# Simple Document Editor

A text and Markdown editor by David Allen, built in Python and Tkinter over a semester of Object-Oriented Design.

![The editor in its dark theme with Find and Replace open](docs/screenshot.webp)

## Run it

```bash
python3 editor.py
```

It needs Python 3 with Tkinter, which most installers include. There is nothing else to install.

All of the code is in `editor.py`. The class diagram is `uml_diagram.drawio`, with an image in `uml_diagram.png`. `milestone-1/` holds the first version, before the design patterns.

## New Feature

Find & Replace: The Edit menu now has Find & Replace (Ctrl+F). Find Next selects the next match after the cursor and goes back to the top when it runs out. Replace All changes every match at once. You can search three ways, plain text, whole word, or regex, so "cat" can be set to not match "category".

Status Bar: The bottom of the window now shows the word count and if the file is Plain Text or Markdown. It updates while you type, not just when you save.

## Design Patterns

Facade: DocumentManager handles all of the file work. Before, my open and save functions mixed the file dialogs, the document creators, and the error handling together. Now the editor only calls new_document(), open_document(), and save_document(). This keeps the current document and the saved text in one place, so the editor code is shorter and easier to follow.

Adapter: TextAreaAdapter sits between the Tkinter Text widget and the rest of my code. My highlighting and search use normal string positions, like 25, but Tkinter needs positions like "1.0 + 25 chars". The adapter converts between them. Because of this, the Document and search classes do not need to know about Tkinter at all.

Observer: EditorEvents keeps a list of functions for each event. When the text changes or a file is opened, saved, or created, an event is sent. The status bar, the window title, and Markdown highlighting subscribe to these events and update themselves. This means I do not have to call every update function from every place that changes something.

Strategy: PlainSearch, WholeWordSearch, and RegexSearch each make their search pattern a different way. FindReplaceDialog uses whichever one is picked with the radio buttons. Find Next and Replace All work the same for every mode, so there is no if statement for each one. Adding a new search mode would only take one new class.

From Milestone 2: Abstract Factory is still used for the themes, Factory Method for the document types, and Builder for the menu bar.

Not Used: I looked at the Command pattern for the menu actions. The Builder already keeps each menu item and its shortcut together, and the Text widget already has undo and redo. Adding Command classes would have added code without fixing a real problem, so I left it out.

## Improvements and Error Handling

Opening and Saving: If you open a file that is not text, like an image or a PDF, the editor shows an error message instead of crashing. Missing files and save problems also show an error message. If saving a new file fails, the editor stays on the old document instead of switching to the broken one.

Find & Replace: An invalid regex shows an error message instead of crashing.

Shortcuts: Ctrl+O used to add a blank line before opening a file because the Text widget has its own Ctrl+O. The menu builder now binds each shortcut on the text box too, so mine runs instead.

Unsaved Changes: The editor now compares the text to the last saved text. If you undo back to the saved version, it does not ask you to save.

## Reflection

Layered Design: Ousterhout explains that each layer of a program should have its own job and that a good module hides a lot of work behind a simple interface (Ousterhout, 2018). My editor has three layers, the GUI, the document processing, and the file handling. The GUI is the Editor, the menus, the status bar, and the Find & Replace window. The document processing is the Document classes and the search strategies, and the file handling is DocumentManager. Because the GUI only uses a few simple methods from the other layers, like save_document() and highlight(), I can change how one part works without having to understand all of the others.

Design Patterns: I think the Observer pattern changed the structure of my editor the most. In Milestone 2, I had to remember to call update_title() myself whenever the document changed. Now all of the updates are set up in one place, so adding the status bar did not mean editing the open, save, and new functions. The Facade was the most useful for cleaning up code because my open and save functions were the messiest part of Milestone 2. Moving the file work into DocumentManager made them shorter and also fixed a bug with failed saves.

Lessons Learned: The biggest thing I learned is that a pattern is only worth it if it fixes a real problem. Ousterhout points out that a lot of small classes that do very little can make a program harder to understand, not easier (Ousterhout, 2018). That is why I left out the Command pattern. I also learned that complexity builds up slowly. Using global variables in Milestone 1 was fine at first, but it made every change after that harder.

Final Refinements: The main improvements were Find & Replace, the status bar, clearer error messages, and the Ctrl+O fix. Users can now search their text, see their word count, and get a clear message when something goes wrong instead of a crash. For maintainability, the Facade and Observer patterns made the editor code shorter and easier to follow. The Adapter also means I can change how highlighting or searching works without touching the Tkinter code.

## Reference

Ousterhout, J. (2018). *A philosophy of software design*. Yaknyam Press.
