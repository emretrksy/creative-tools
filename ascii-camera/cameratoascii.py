import cv2
import numpy as np
import threading
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk

ASCII_CHARS = "@%8&#oaO0zvunxr/|()1258{}[]?-_+~<>i!lI;:,\"^`* "

class AsciiCameraApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ASCII Camera Pro")
        self.root.configure(bg="#1e1e1e")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.window_w = 640
        self.window_h = 480
        self.font_size = 14
        self.frame_skip = 2
        
        self.char_cache = None
        self.char_w, self.char_h = 0, 0
        
        self.ascii_frame = None
        self.last_frame = None
        self.running = True
        self.lock = threading.Lock()

        self.setup_gui()
        self.update_font_cache()

        self.cap = cv2.VideoCapture(0)
        self.frame_count = 0

        self.root.after(10, self.video_loop)
        self.root.after(30, self.update_display)

    def setup_gui(self):
        self.main_frame = tk.Frame(self.root, bg="#1e1e1e")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self.video_label = tk.Label(self.main_frame, bg="black")
        self.video_label.pack(side=tk.LEFT, padx=10, pady=10)
        
        self.root.bind("<MouseWheel>", self.on_mousewheel)
        self.root.bind("<plus>", self.increase_res)
        self.root.bind("<minus>", self.decrease_res)
        self.root.bind("<Button-1>", self.remove_focus)

        self.panel = tk.Frame(self.main_frame, bg="#2d2d2d", padx=15, pady=15)
        self.panel.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)

        self.unlimited_var = tk.BooleanVar(value=False)
        self.chk_unlimited = tk.Checkbutton(
            self.panel, text="sınırsız renk", variable=self.unlimited_var, 
            command=self.toggle_inputs, bg="#2d2d2d", fg="white", 
            selectcolor="#444444", activebackground="#2d2d2d", activeforeground="white"
        )
        self.chk_unlimited.pack(anchor="w", pady=5)

        tk.Label(self.panel, text="renk sayısı:", bg="#2d2d2d", fg="white").pack(anchor="w", pady=(10, 0))
        self.color_entry_var = tk.StringVar(value="8")
        self.color_entry_var.trace_add("write", self.validate_color_input)
        
        self.color_entry = tk.Entry(self.panel, textvariable=self.color_entry_var, width=10, bg="#444", fg="white", insertbackground="white")
        self.color_entry.pack(anchor="w", pady=2)
        
        self.error_label = tk.Label(self.panel, text="", bg="#2d2d2d", fg="#ff4444", font=("Arial", 8))
        self.error_label.pack(anchor="w", pady=(0, 5))

        tk.Label(self.panel, text="yaygınlık <---> çeşitlilik", bg="#2d2d2d", fg="white").pack(anchor="w", pady=(15, 0))
        self.variety_scale = tk.Scale(self.panel, from_=0, to=100, orient=tk.HORIZONTAL, bg="#2d2d2d", fg="white", highlightthickness=0)
        self.variety_scale.set(0)
        self.variety_scale.pack(anchor="w", pady=5)
        
        tk.Label(self.panel, text="mouse tekeri: font boyutu\n+ / - tuşları: çözünürlük", bg="#2d2d2d", fg="#aaaaaa", justify="left").pack(anchor="w", pady=(30, 0))

    def remove_focus(self, event):
        if event.widget != self.color_entry:
            self.root.focus_set()

    def validate_color_input(self, *args):
        val = self.color_entry_var.get()
        if not val:
            self.error_label.config(text="")
            return
            
        try:
            num = int(val)
            if num <= 0:
                self.error_label.config(text="geçerli bir numara yazın")
            elif num > 256:
                self.error_label.config(text="kasmaması için maks 256")
            else:
                self.error_label.config(text="")
        except ValueError:
            self.error_label.config(text="geçerli bir numara yazın")

    def toggle_inputs(self):
        if self.unlimited_var.get():
            self.color_entry.config(state="disabled")
            self.variety_scale.config(state="disabled")
            self.error_label.config(text="")
        else:
            self.color_entry.config(state="normal")
            self.variety_scale.config(state="normal")
            self.validate_color_input()

    def on_mousewheel(self, event):
        with self.lock:
            if event.delta > 0:
                self.font_size += 2
            else:
                self.font_size = max(6, self.font_size - 2)
            self.update_font_cache()

    def increase_res(self, event):
        with self.lock:
            self.window_w += 40
            self.window_h += 30

    def decrease_res(self, event):
        with self.lock:
            self.window_w = max(160, self.window_w - 40)
            self.window_h = max(120, self.window_h - 30)

    def update_font_cache(self):
        try:
            font = ImageFont.truetype("DejaVuSansMono.ttf", self.font_size)
        except:
            font = ImageFont.load_default()

        self.char_w = max(1, int(self.font_size * 0.6))
        self.char_h = max(1, self.font_size)

        cache = []
        for char in ASCII_CHARS:
            img = Image.new('L', (self.char_w, self.char_h), 0)
            draw = ImageDraw.Draw(img)
            draw.text((0, 0), char, font=font, fill=255)
            arr = np.array(img, dtype=np.float32)
            arr = np.where(arr > 127, 1.0, 0.0).astype(np.float32)
            cache.append(arr[..., np.newaxis])
        
        self.char_cache = np.array(cache)

    def apply_hybrid_color_selection(self, image, k_colors, variety_ratio):
        z = image.reshape((-1, 3)).astype(np.float32)
        unique_z = np.unique(z, axis=0)
        
        k_colors = min(k_colors, len(unique_z), 256)
        if k_colors < 2:
            return image

        # barın yüzdesine göre kotayı dağıtıyoruz
        n_variety = int(round((variety_ratio / 100.0) * k_colors))
        n_dominant = k_colors - n_variety

        centers = []

        # 1. ADIM: YAYGIN RENKLERİ BUL (K-Means ile)
        if n_dominant > 0:
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            ret, labels, dom_centers = cv2.kmeans(z, n_dominant, None, criteria, 3, cv2.KMEANS_RANDOM_CENTERS)
            centers.extend(dom_centers)

        # 2. ADIM: AYKIRI / UZAK RENKLERİ BUL (Max-Min Algoritması)
        if n_variety > 0:
            if len(centers) > 0:
                working_centers = np.array(centers)
            else:
                # eğer hiç yaygın renk istenmediyse, başlangıç olarak ortam ortalamasını referans al
                mean_c = np.mean(unique_z, axis=0)
                working_centers = np.array([mean_c])

            variety_centers = []
            
            for i in range(n_variety):
                # bütün benzersiz renklerin mevcut seçilmiş merkezlere uzaklığını ölç
                dists = np.linalg.norm(unique_z[:, None] - working_centers[None, :], axis=2)
                min_dists = np.min(dists, axis=1) # her rengin en yakın merkeze olan uzaklığı
                
                # en yakın merkeze bile EN UZAK olan (en aykırı) rengi seç
                furthest_color = unique_z[np.argmax(min_dists)]
                variety_centers.append(furthest_color)

                # eğer başlangıçta ortalamayı kullandıysak onu silip yerine ilk bulduğumuz gerçek ucu koyalım
                if len(centers) == 0 and i == 0:
                    working_centers = np.array([furthest_color])
                else:
                    working_centers = np.vstack((working_centers, furthest_color))

            centers.extend(variety_centers)

        final_centers = np.array(centers, dtype=np.float32)

        # 3. ADIM: ASIL GÖRÜNTÜYÜ BU YENİ PALETE UYARLA
        distances = np.linalg.norm(z[:, None] - final_centers[None, :], axis=2)
        closest = np.argmin(distances, axis=1)
        
        res = final_centers[closest].astype(np.uint8)
        return res.reshape(image.shape)

    def image_to_ascii(self, image, win_w, win_h, c_w, c_h, cache, is_unlimited, k_colors, variety_ratio):
        image = cv2.flip(image, 1)

        width = win_w // c_w
        height = win_h // c_h

        if width <= 0 or height <= 0:
            return np.zeros((win_h, win_w, 3), dtype=np.uint8)

        gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        resized_gray = cv2.resize(gray_image, (width, height))
        resized_color = cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)

        if not is_unlimited:
            if k_colors == 1:
                mean_color = np.mean(resized_color, axis=(0,1)).astype(np.uint8)
                resized_color[:, :] = mean_color
            elif k_colors >= 2:
                # yeni hibrid fonksiyonumuzu çağırıyoruz
                resized_color = self.apply_hybrid_color_selection(resized_color, k_colors, variety_ratio)

        indices = (resized_gray.astype(int) * len(ASCII_CHARS)) // 256
        indices = np.clip(indices, 0, len(ASCII_CHARS) - 1)

        ascii_img = np.zeros((win_h, win_w, 3), dtype=np.uint8)

        for y in range(height):
            for x in range(width):
                char_idx = indices[y, x]
                color = resized_color[y, x] 
                
                patch = cache[char_idx] * color
                
                y_start, y_end = y * c_h, (y + 1) * c_h
                x_start, x_end = x * c_w, (x + 1) * c_w
                
                y_end = min(y_end, win_h)
                x_end = min(x_end, win_w)
                
                ascii_img[y_start:y_end, x_start:x_end] = patch[:y_end-y_start, :x_end-x_start].astype(np.uint8)

        return cv2.cvtColor(ascii_img, cv2.COLOR_BGR2RGB)

    def process_frame_thread(self, frame, win_w, win_h, c_w, c_h, cache, is_unlimited, k_colors, variety_ratio):
        if self.last_frame is not None and np.array_equal(frame, self.last_frame):
            return

        temp_ascii = self.image_to_ascii(frame, win_w, win_h, c_w, c_h, cache, is_unlimited, k_colors, variety_ratio)

        with self.lock:
            self.ascii_frame = temp_ascii
            self.last_frame = frame.copy()

    def video_loop(self):
        if not self.running: return

        ret, frame = self.cap.read()
        if ret:
            self.frame_count += 1
            if self.frame_count % self.frame_skip == 0:
                is_unlim = self.unlimited_var.get()
                variety = self.variety_scale.get()
                
                k_col = 8 
                if not is_unlim:
                    try:
                        val = int(self.color_entry_var.get())
                        if val > 0:
                            k_col = min(val, 256) 
                    except ValueError:
                        pass 

                with self.lock:
                    curr_cache = self.char_cache
                    curr_win_w, curr_win_h = self.window_w, self.window_h
                    curr_c_w, curr_c_h = self.char_w, self.char_h

                if curr_cache is not None:
                    threading.Thread(
                        target=self.process_frame_thread, 
                        args=(frame, curr_win_w, curr_win_h, curr_c_w, curr_c_h, curr_cache, is_unlim, k_col, variety),
                        daemon=True
                    ).start()

        self.root.after(10, self.video_loop)

    def update_display(self):
        if not self.running: return

        with self.lock:
            frame_to_show = self.ascii_frame

        if frame_to_show is not None:
            img = Image.fromarray(frame_to_show)
            imgtk = ImageTk.PhotoImage(image=img)
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        self.root.after(30, self.update_display)

    def on_close(self):
        self.running = False
        self.cap.release()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = AsciiCameraApp(root)
    root.mainloop()