import pygame
from pynput.mouse import Controller, Button
import ctypes
import time
from itertools import combinations
import pyautogui


# Mouse kontrolü için pynput
mouse = Controller()

# Pygame'i başlat
pygame.init()

# Gamepad'i başlat
pygame.joystick.init()
if pygame.joystick.get_count() == 0:
    print("Gamepad bulunamadı. Lütfen bir gamepad bağlayın ve tekrar deneyin.")
    exit()

# İlk gamepad'i seç
joystick = pygame.joystick.Joystick(0)
joystick.init()
print(f"Gamepad: {joystick.get_name()} bağlandı.")

# Hassasiyet ayarı
sensitivity = 7
fast_sensitivity = 14
super_fast_sensitivity = 27
scroll_sensitivity = 1  # Tekerlek hareketi için hassasiyet

# Ölü bölge tanımı (çok küçük hareketleri sıfır kabul et)
deadzone = 0.1

# Basılı tutma kontrolü için durum değişkenleri
is_holding_left = False
last_right_click_time = 0
right_click_cooldown = 0.2

# Klavye modunda harf yazdırma
keyboard_mode = False
key_input_delay = 0.5  # Tuş kombinasyonları arasında maksimum süre
last_delete_time = 0
last_enter_time = 0
l2_pressed = False  # L2 basılı kontrol
cooldown_time = 0.2  # Delete ve Enter için cooldown süresi
delete_start_time = None  # Delete başlangıç zamanı

# İngilizce alfabeyi kullanım sıklığına göre sıralama (en sık harfler önce)
letter_frequency = "etaoinshrdlcumwfgypbvkjxqz"
other_frequency = ":).(,]'[1}02{3456789"

# Kullanılabilecek tuşlar: Y (0), B (1), A (2), X (3), R1 (5), R2 (7), L2 (6), sol ok (8), sağ ok (9), yukarı ok (10), aşağı ok (11)
buttons = [0, 1, 2, 3, 4]
key_map = {} # 0
other_map = {} # 1
mode = 0


# Kombinasyonları oluştur
index = 0
for r in range(1, 5):  # Tekli ve ikili tuş kombinasyonları
    for combo in combinations(buttons, r):
        if index < len(letter_frequency):
            key_map[combo] = letter_frequency[index]
            index += 1

index = 0
for ro in range(1, 4):  # Tekli ve ikili tuş kombinasyonları
    for comboo in combinations(buttons, ro):
        if index < len(other_frequency):
            other_map[comboo] = other_frequency[index]
            index += 1

print("Key Map:", key_map)
print("Other Map:", other_map)


mode_map = key_map

# Harf yazdırma ve kontrol
current_combo = []
last_key_time = 0

def send_key(char):
    pyautogui.typewrite(char)  # Karakteri yazdır

def reset_combo():
    global current_combo
    current_combo = []

try:
    while True:
        """
        for i in range(joystick.get_numbuttons()):
            if joystick.get_button(i):
                print(f"Button {i} pressed")

        for i in range(joystick.get_numaxes()):
            if joystick.get_axis(i) != 0:
                print(f"Axis {i}: {joystick.get_axis(i)}")
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()

        # Analog çubuklardan girdiyi al (sol analog mouse hareketi için)
        x_axis = joystick.get_axis(0)  # Sol analog çubuğun X ekseni
        y_axis = joystick.get_axis(1)  # Sol analog çubuğun Y ekseni
        
        # Ölü bölge kontrolü
        if abs(x_axis) < deadzone:
            x_axis = 0
        if abs(y_axis) < deadzone:
            y_axis = 0

        if not keyboard_mode:
            # Mouse hareketi
            sensitivity = 7
            if joystick.get_button(7):
                sensitivity = fast_sensitivity
            mouse.move(x_axis * sensitivity, y_axis * sensitivity)

            if joystick.get_button(7) and joystick.get_button(6):
                sensitivity = super_fast_sensitivity
            mouse.move(x_axis * sensitivity, y_axis * sensitivity)

            # Sağ analog yukarı/aşağı tekerlek hareketi
            scroll_y = joystick.get_axis(2)  # Sağ analog çubuğun Y ekseni
            if abs(scroll_y) > deadzone:
                mouse.scroll(0, -scroll_y * scroll_sensitivity)

            # X tuşu sol tıklama ve basılı tutma
            if joystick.get_button(3):
                if not is_holding_left:
                    mouse.press(Button.left)
                    is_holding_left = True
            else:
                if is_holding_left:
                    mouse.release(Button.left)
                    is_holding_left = False

            time.sleep(0.01)  # Girdileri sabitlemek için kısa bir bekleme süresi

            # B tuşu sağ tıklama (cooldown ile)
            current_time = time.time()
            if joystick.get_button(1) and current_time - last_right_click_time > right_click_cooldown:
                mouse.click(Button.right)
                last_right_click_time = current_time

            # Sağ analog tıklama orta tuş
            if joystick.get_button(11):
                mouse.click(Button.middle)
                time.sleep(0.2)  # Hızlı geçişi önlemek için bekleme

        # Klavye modu geçişi (L1 tuşu)
        if joystick.get_button(4):
            keyboard_mode = not keyboard_mode
            time.sleep(0.2)  # Hızlı geçişi önlemek için bekleme


        if keyboard_mode:
            # Kombinasyonları kontrol et
            for btn in buttons:
                if joystick.get_button(btn):
                    if btn not in current_combo:
                        current_combo.append(btn)
                        last_key_time = time.time()

            if mode==0: mode_map = key_map
            if mode==1: mode_map = other_map

            if joystick.get_button(10):
                if mode==0: mode = 1
                elif mode==1: mode = 0
                time.sleep(0.5)  # Hızlı geçişi önlemek için bekleme


            # Kombinasyon tamamlandıysa harfi yazdır
            current_time = time.time()
            if current_combo and current_time - last_key_time > key_input_delay:
                combo_tuple = tuple(sorted(current_combo))
                if combo_tuple in mode_map:
                    print(f"Kombinasyon: {combo_tuple}, Harf: {mode_map.get(combo_tuple)}")
                    send_key(mode_map[combo_tuple])
                reset_combo()

            # L2 tuşu kombinasyonu tamamlayıp sıradaki harfe geçer
            if joystick.get_button(6) and not l2_pressed:
                l2_pressed = True
                combo_tuple = tuple(sorted(current_combo))
                if combo_tuple in mode_map:
                    print(f"Kombinasyon: {combo_tuple}, Harf: {mode_map.get(combo_tuple)}")
                    send_key(mode_map[combo_tuple])
                reset_combo()

            if not joystick.get_button(6) and l2_pressed:
                l2_pressed = False

            # R1 silme, R2 Enter tuşları

            if joystick.get_button(5):  # R1
                current_time = time.time()
                if delete_start_time is None:  # İlk basış zamanı
                    delete_start_time = current_time

                elapsed_time = current_time - delete_start_time

                # Normal ve hızlı silme için cooldown süresi
                if elapsed_time <= 1:  # 1 saniyeden kısa süreli basış
                    if current_time - last_delete_time > cooldown_time:
                        ctypes.windll.user32.keybd_event(0x08, 0, 0, 0)  # Backspace
                        ctypes.windll.user32.keybd_event(0x08, 0, 2, 0)
                        last_delete_time = current_time
                elif 1 < elapsed_time < 3:  # 1 saniyeden uzun süreli basış (hızlı silme)
                    fast_cooldown_time = 0.1  # Daha hızlı silme için cooldown
                    if current_time - last_delete_time > fast_cooldown_time:
                        ctypes.windll.user32.keybd_event(0x08, 0, 0, 0)  # Backspace
                        ctypes.windll.user32.keybd_event(0x08, 0, 2, 0)
                        last_delete_time = current_time
                else:  # 3 saniyeden uzun süreli basış (hızlı silme)
                    fast_cooldown_time = 0.05  # Daha hızlı silme için cooldown
                    if current_time - last_delete_time > fast_cooldown_time:
                        ctypes.windll.user32.keybd_event(0x08, 0, 0, 0)  # Backspace
                        ctypes.windll.user32.keybd_event(0x08, 0, 2, 0)
                        last_delete_time = current_time

            else:
                delete_start_time = None  # Tuş bırakıldığında sıfırlanır

            if joystick.get_button(7):  # R2
                if current_time - last_enter_time > cooldown_time:
                    ctypes.windll.user32.keybd_event(0x0D, 0, 0, 0)  # Enter
                    ctypes.windll.user32.keybd_event(0x0D, 0, 2, 0)
                    last_enter_time = current_time

        time.sleep(0.01)

except KeyboardInterrupt:
    print("Çıkılıyor...")
    pygame.quit()
