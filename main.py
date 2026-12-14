import tkinter as tk
from tkinter import ttk
import numpy as np
import time
import random
import copy
from PIL import Image


PIXEL = 30
WIDTH, HEIGHT = 16*PIXEL, 18*PIXEL
window = tk.Tk()
canvas = tk.Canvas(
    window,
    width=WIDTH,
    height=HEIGHT,
    highlightthickness=0)
canvas.pack()

folder = "pixel-art-16x16-1.4m"

tokens = np.load(f"{folder}/tokens.npy", mmap_mode="r")
palette = np.load(f"{folder}/palette.npy")

def make_transparent(hex_color, opacity):
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)

    r = int(r * opacity + 255 * (1 - opacity))
    g = int(g * opacity + 255 * (1 - opacity))
    b = int(b * opacity + 255 * (1 - opacity))

    return f"#{r:02X}{g:02X}{b:02X}"

def get_text_color(hex_color):
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)

    brightness = (r * 299 + g * 587 + b * 114) / 1000

    return "black" if brightness > 128 else "white"

class Cursor:
    def __init__(self, colors):
        self.colors = colors
        self.current_color = self.colors[0][0]
        self.current_color_index = 1

    def set_current_color(self, new_index):
        self.current_color = self.colors[new_index-1][0]
        self.current_color_index = new_index

    def next_color(self):
        self.current_color_index = self.current_color_index % len(self.colors) + 1
        self.current_color = self.colors[self.current_color_index - 1][0]

class Sprite:
    def __init__(self, index=0):
        self.sprite_index = index
        self.sprite = tokens[self.sprite_index].reshape(16, 16)
        self.colored_sprite = None
        self.colored = [[0 for _ in range(16)] for _ in range(16)]
        self.revealed = False
        self.colors = []
        self.pixel_ids = [[None for _ in range(16)] for _ in range(16)]
        self.text_ids = [[None for _ in range(16)] for _ in range(16)]
        self.cursor = None

    def reduce_colors(self, max_colors=16):
        pixels = np.array(self.pixels, dtype=np.uint8)
        mask = pixels[:, :, 3] != 0
        rgb = pixels[:, :, :3]
        image = Image.fromarray(rgb, "RGB")
        reduced = np.array(image.quantize(colors=max_colors).convert("RGB"))
        pixels[:, :, :3][mask] = reduced[mask]
        self.pixels = pixels.tolist()
        self.colored_sprite = copy.deepcopy(self.pixels)
        return self.pixels

    def get_colors(self, pixels):
        colors = []
        for row in pixels:
            for column in row:
                if column[3] != 0 and column[:3] not in colors:
                    colors.append(column[:3])

        return colors

    def sort_colors(self, color_list):
        return sorted(color_list, key=lambda x: x[1])

    def get_color_amount(self, color_list):
        result = []
        for color in color_list:
            color = list(color)
            found = False
            for item in result:
                if item[0] == color:
                    item[1] += 1
                    found = True
                    break
            if not found:
                result.append([color, 1])
        return sorted(result, key=lambda x: x[0][1])

    def draw_colors(self):
        self.colors = self.sort_colors(self.get_colors(self.colored_sprite))
        self.cursor = Cursor(self.get_color_amount(self.colors))
        self.draw_actaual_colors()
        
            
    def draw_actaual_colors(self):
        canvas.delete("color")
        for color_index in range(len(self.colors)):
            r, g, b = self.colors[color_index]
            color = f"#{r:02x}{g:02x}{b:02x}"
            if [r,g,b] == self.cursor.current_color:
                current_color_index = color_index
                current_color = color
                continue
            else:
                canvas.create_rectangle(
                    PIXEL * color_index,
                    HEIGHT - PIXEL,
                    PIXEL * (color_index + 1),
                    HEIGHT,
                    fill=color, outline=color, tags="color")

        # TO DRAW IT IN THE FIRST PLANE
        canvas.create_rectangle(
            PIXEL * current_color_index - PIXEL * 0.2,
            HEIGHT - PIXEL * 1.2,
            PIXEL * (current_color_index + 1) + PIXEL * 0.2,
            HEIGHT + PIXEL * 0.2,
            fill=current_color, outline=current_color, tags="color")
        canvas.create_text(
            PIXEL * (current_color_index + 0.5),
            HEIGHT - PIXEL * 0.5,
            text=str(current_color_index + 1),
            font=("Arial", 14, "bold"),
            fill=get_text_color(current_color))

    def load_sprite(self, index=None):
        self.revealed = False
        self.sprite_index = index if index is not None else self.sprite_index
        self.sprite = tokens[self.sprite_index].reshape(16, 16)
        rgb = palette[self.sprite]
        alpha = (self.sprite != 0) * 255
        self.pixels = np.dstack((rgb, alpha)).astype("uint8").tolist()
        self.colored_sprite = copy.deepcopy(self.pixels)
        self.pixel_ids = [[None for _ in range(16)] for _ in range(16)]
        return self.pixels

    def make_greyscale(self):
        new_pixels = self.pixels
        self.colored = [[0 for _ in range(16)] for _ in range(16)]
        for row in range(len(new_pixels)):
            for column in range(len(new_pixels[row])):
                r, g, b, a = new_pixels[row][column]
                gray = (r + g + b) // 3
                a = 0 if a == 0 else 150

                new_pixels[row][column] = [gray, gray, gray, a]

        self.draw_sprite(new_pixels)
        return new_pixels

    def get_color(self, row, column):
        if self.colored[row][column] == 1:
            return
        if self.colored_sprite[row][column][3] == 0:
            return

        self.update_pixel(row, column)

    def update_pixel(self, row, column):
        print(self.cursor.current_color_index)
        r, g, b, a = self.colored_sprite[row][column]
        color = f"#{r:02x}{g:02x}{b:02x}" if self.cursor.current_color == self.colored_sprite[row][column][:3] else make_transparent(f"#{r:02x}{g:02x}{b:02x}", 0.5)
        canvas.itemconfig(
            self.pixel_ids[row][column],
            fill=color,
            outline=color)
        if self.cursor.current_color == self.colored_sprite[row][column][:3]:
            canvas.delete(self.text_ids[row][column])
            self.colored[row][column] = 1
        self.revealed = all(self.colored[r][c] == 1 for r in range(16) for c in range(16) if self.colored_sprite[r][c][3] != 0)

    def color_next_pixel(self):
        for row in range(16):
            for column in range(16):
                if self.colored[row][column] == 0 and self.pixels[row][column][3] != 0:
                    self.get_color(row, column)
                    return

    def draw_sprite(self, image=None):
        self.pixels = image if image is not None else self.pixels

        for row in range(len(self.pixels)):
            for column in range(len(self.pixels[row])):
                r, g, b, a = self.pixels[row][column]
                if a == 0:
                    continue
                if self.colored[row][column] == 0:
                    alpha = a / 255
                    r = int(r * alpha + 255 * (1 - alpha))
                    g = int(g * alpha + 255 * (1 - alpha))
                    b = int(b * alpha + 255 * (1 - alpha))

                color = f"#{r:02x}{g:02x}{b:02x}"
                self.pixel_ids[row][column] = canvas.create_rectangle(
                    PIXEL * column,
                    PIXEL * row,
                    PIXEL * (column + 1),
                    PIXEL * (row + 1),
                    fill=color,
                    outline=color)
                self.text_ids[row][column] = canvas.create_text(
                    PIXEL * column + PIXEL / 2,
                    PIXEL * row + PIXEL / 2,
                    text=str(self.colors.index(self.colored_sprite[row][column][:3])+1),
                    fill="black")
                
        self.revealed = all(self.colored[r][c] == 1 for r in range(16) for c in range(16) if self.colored_sprite[r][c][3] != 0)

    def reveal(self):
        for row in range(16):
            for column in range(16):
                if self.colored_sprite[row][column][3] == 0:
                    continue
                r, g, b, a = self.colored_sprite[row][column]
                color = f"#{r:02x}{g:02x}{b:02x}"
                canvas.itemconfig(
                    self.pixel_ids[row][column],
                    fill=color,
                    outline=color)
                canvas.delete(self.text_ids[row][column])
                self.colored[row][column] = 1
        self.revealed = True
                
                

def get_grid(x, y, pixel_size=PIXEL, dimension=(16,16)):
    if not (0 <= x < dimension[0] * pixel_size and 0 <= y < dimension[1] * pixel_size):
        return
    x = max(x // pixel_size, 0)
    y = max(y // pixel_size, 0)
    return (x,y)

def next_sprite(event=None):
    canvas.delete("all")
    sprite.load_sprite(random.randint(1,1400000))
    sprite.reduce_colors(16)
    sprite.draw_colors()
    sprite.make_greyscale()
    sprite.cursor.set_current_color(1)
    
def next_pixel(event=None):
    sprite.color_next_pixel()

def reveal_all(event=None):
    sprite.reveal()

def click_pixel(event):
    try:
        sprite.get_color(get_grid(event.x, event.y)[1], get_grid(event.x, event.y)[0])
    except TypeError:
        pass
    if sprite.revealed:
        sprite.revealed = False
        window.after(1000, next_sprite)

def next_color_cursor(event):
    sprite.cursor.next_color()
    sprite.draw_actaual_colors()

sprite = Sprite()
next_sprite()
canvas.focus_set()

canvas.bind("<ButtonPress-1>", click_pixel)
canvas.bind("<B1-Motion>", click_pixel)
canvas.bind("<Button-3>", reveal_all)
window.bind("<space>", next_sprite)
window.bind("<k>", next_color_cursor)

window.mainloop()
