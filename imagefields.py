import tkinter as Tk
from tkinter import ttk
import wckToolTips

# separates the images folders in the 'images' configuration value
SEPARATOR = '|'
# rows left under the folders for the ones added by the user, an empty row takes no room
FIRST_ROW_BELOW = 100


class ImageFields:
    """One line per images folder in the images frame, the + button of the first one adds a line"""

    def __init__(self, frame, guiStrings, guiVars, browse):
        self.frame = frame
        self.guiStrings = guiStrings
        self.guiVars = guiVars
        self.browse = browse
        # guiVars key of each line, which is also its label
        self.keys = []

    def draw(self, value):
        paths = [path.strip() for path in value.split(SEPARATOR) if path.strip()]
        for path in paths or ['']:
            self.__addRow(path)

        addButton = ttk.Button(self.frame, text='+', width=2, command=lambda: self.__addRow(''))
        addButton.grid(column=2, row=0, padx=(0, 5))
        wckToolTips.register(addButton, 'Add another images folder')

    def __addRow(self, path):
        row = len(self.keys)
        if row >= FIRST_ROW_BELOW:
            return
        key = self.guiStrings['images'].label + ' #' + str(row + 1)
        self.keys.append(key)
        label = ttk.Label(self.frame, text=key)
        wckToolTips.register(label, self.guiStrings['images'].help)
        label.grid(column=0, row=row, padx=5, sticky="W")
        self.guiVars[key] = Tk.StringVar()
        self.guiVars[key].set(path)
        entry = ttk.Entry(self.frame, textvariable=self.guiVars[key])
        entry.grid(column=1, row=row, padx=5, sticky="WE")
        button = ttk.Button(self.frame, text=self.guiStrings['selectImages'].label,
                            command=lambda: self.browse(key))
        button.grid(column=3, row=row, padx=5, sticky="WE")
        wckToolTips.register(button, self.guiStrings['selectImages'].help)

    def value(self):
        """The configuration value, empty lines are dropped"""
        paths = [self.guiVars[key].get().strip() for key in self.keys]
        return SEPARATOR.join(path for path in paths if path)

    def filledKeys(self):
        return [key for key in self.keys if self.guiVars[key].get().strip()]


def alignLabelColumns(*frames):
    """Same width for the label column of all the frames, so that their text inputs start at the same place"""
    labels = [widget for frame in frames for widget in frame.grid_slaves(column=0) if isinstance(widget, ttk.Label)]
    # 10 is the horizontal padding of the labels
    width = max(label.winfo_reqwidth() for label in labels) + 10
    for frame in frames:
        frame.grid_columnconfigure(0, minsize=width)
