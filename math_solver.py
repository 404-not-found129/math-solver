import tkinter as tk
from tkinter import messagebox
import pyautogui
import pytesseract
from PIL import Image, ImageTk
import numexpr
import io
import os
import shutil
import subprocess

# If tesseract is not in your PATH, include the following line
# pytesseract.pytesseract.tesseract_cmd = r'<full_path_to_your_tesseract_executable>'
# Example for Windows:
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class Screenshotter:
    def __init__(self, root, on_screenshot_done):
        self.root = root
        self.on_screenshot_done = on_screenshot_done
        self.screenshot_window = tk.Toplevel(self.root)
        self.screenshot_window.attributes("-fullscreen", True)
        self.screenshot_window.attributes("-alpha", 0.3)
        self.screenshot_window.bind("<Button-1>", self.on_mouse_press)
        self.screenshot_window.bind("<B1-Motion>", self.on_mouse_drag)
        self.screenshot_window.bind("<ButtonRelease-1>", self.on_mouse_release)
        self.canvas = tk.Canvas(self.screenshot_window, cursor="cross")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.start_x = None
        self.start_y = None
        self.rect = None

    def on_mouse_press(self, event):
        self.start_x = self.canvas.canvasx(event.x)
        self.start_y = self.canvas.canvasy(event.y)
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, outline='red', width=2)

    def on_mouse_drag(self, event):
        cur_x = self.canvas.canvasx(event.x)
        cur_y = self.canvas.canvasy(event.y)
        self.canvas.coords(self.rect, self.start_x, self.start_y, cur_x, cur_y)

    def on_mouse_release(self, event):
        end_x = self.canvas.canvasx(event.x)
        end_y = self.canvas.canvasy(event.y)
        self.screenshot_window.destroy()
        self.take_screenshot(self.start_x, self.start_y, end_x, end_y)

    def take_screenshot(self, x1, y1, x2, y2):
        self.root.deiconify()
        # Ensure x1 < x2 and y1 < y2
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)

        # Convert coordinates to integers
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

        screenshot = pyautogui.screenshot(region=(x1, y1, x2 - x1, y2 - y1))
        self.on_screenshot_done(screenshot)

class MathSolverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Math Solver")

        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(padx=10, pady=10)

        self.screenshot_button = tk.Button(self.main_frame, text="Take Screenshot", command=self.start_screenshot)
        self.screenshot_button.pack(pady=10)

        self.result_label = tk.Label(self.main_frame, text="Result will be shown here")
        self.result_label.pack(pady=10)

        self.image_label = tk.Label(self.main_frame)
        self.image_label.pack(pady=10)


    def start_screenshot(self):
        self.root.withdraw()
        # On Wayland (Hyprland, Sway, GNOME, KDE) apps can't read the screen directly, so the
        # overlay + pyautogui approach captures nothing. Use slurp to pick the area and grim to grab it.
        if os.environ.get("WAYLAND_DISPLAY") and shutil.which("grim") and shutil.which("slurp"):
            self.root.after(200, self.wayland_screenshot)
            return
        self.screenshotter = Screenshotter(self.root, self.on_screenshot_done)

    def wayland_screenshot(self):
        try:
            area = subprocess.run(["slurp"], capture_output=True, text=True)
            if area.returncode != 0 or not area.stdout.strip():
                self.root.deiconify()  # selection cancelled
                return
            png = subprocess.run(["grim", "-g", area.stdout.strip(), "-"], capture_output=True, check=True).stdout
            self.on_screenshot_done(Image.open(io.BytesIO(png)))
        except Exception as e:
            self.root.deiconify()
            messagebox.showerror("Screenshot failed", str(e))

    def on_screenshot_done(self, screenshot):
        self.root.deiconify()
        self.display_screenshot(screenshot)
        
        extracted_text = extract_text_from_image(screenshot)
        print(f"Extracted text: '{extracted_text}'")
        if extracted_text.strip():
            result = solve_equation(extracted_text)
            print(f"Result: {result}")
            self.result_label.config(text=f"Result: {result}")
            messagebox.showinfo("Result", f"Extracted Equation: {extracted_text}\nResult: {result}")
        else:
            print("Could not extract any text.")
            self.result_label.config(text="Could not extract any text.")
            messagebox.showwarning("Warning", "Could not extract any text from the screenshot.")


    def display_screenshot(self, screenshot):
        screenshot.thumbnail((300, 300))
        self.photo = ImageTk.PhotoImage(screenshot)
        self.image_label.config(image=self.photo)


def extract_text_from_image(image):
    # Convert the image to grayscale to improve OCR accuracy
    image = image.convert('L')
    text = pytesseract.image_to_string(image)
    return text

def solve_equation(equation):
    try:
        # Sanitize the equation string to handle common OCR errors
        equation = equation.replace('x', '*').replace('X', '*')
        # Remove any characters that are not part of a valid math expression
        equation = ''.join(c for c in equation if c in '0123456789+-*/(). ')
        result = numexpr.evaluate(equation)
        return result
    except Exception as e:
        return f"Error evaluating equation: {e}"

if __name__ == "__main__":
    root = tk.Tk()
    app = MathSolverApp(root)
    root.mainloop()
