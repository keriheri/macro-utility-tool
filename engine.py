import time
import threading
import win32api
import win32con
import win32gui
import win32process
import logging
from logging.handlers import RotatingFileHandler
import random
import os
import ctypes
import winsound
from pynput import keyboard, mouse

try:
    handler = RotatingFileHandler('keriheri_diagnostics.log', maxBytes=1024*1024, backupCount=2)
    logging.basicConfig(
        handlers=[handler], 
        level=logging.INFO, 
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    logging.info("--- URUCHOMIENIE SILNIKA MAKRA: KERIHERI CLICKER ---")
except Exception: 
    pass

try:
    ctypes.windll.user32.SetProcessDPIAware()
except Exception:
    pass

class MacroEngine:
    def __init__(self):
        try:
            pid = win32api.GetCurrentProcess()
            win32process.SetPriorityClass(pid, win32process.HIGH_PRIORITY_CLASS)
            logging.info("High Priority CPU Class: SUCCESS")
        except Exception as e:
            logging.warning(f"High Priority CPU Class Failed: {e}")

        self.running = True
        self.global_enabled = False  
        
        self.is_mc_focused = False  
        self.action_lock = threading.Lock() 
        
        self.active_slot = 1
        self.in_chat = False
        self.in_eq = False
        
        self.ppm_bind_pressed = False
        self.ppm_toggle_active = False
        self.lpm_toggle_active = False
        
        self.physical_lpm_held = False
        self.physical_ppm_held = False
        
        self.injected_lpm_down = 0
        self.injected_lpm_up = 0
        self.injected_ppm_down = 0
        self.injected_ppm_up = 0
        
        self.click_lock = threading.Lock()
        self.kb_ctrl = keyboard.Controller()
        
        self.mining_active = False
        self.mining_mode = 0 
        self.mining_paused = False
        self.mining_sneak_active = False
        
        self.vescape_active = False
        self.garda_active = False
        
        self.last_food_time = time.perf_counter()
        self.last_afk_jump = time.perf_counter() 
        self.last_cmds_time = {}
        self.last_leaves_repair_time = time.perf_counter()
        self.last_toggle_times = {} 
        self.pressed_keys = set()
        
        self.was_lpm_active = False
        self.last_block_time = 0.0
        self.last_wtap_time = 0.0
        
        self.combat_start_time = 0.0
        self.last_jitter_dx = 0
        self.last_jitter_dy = 0
        
        self.last_activity_time = time.perf_counter()
        self.gui_hide_toggle = False
        
        self.settings = {
            "global_bind": "f4", 
            "hide_bind": "insert", 
            "panic_bind": "delete",
            "accent_color": "#E84118", 
            "lpm_active": False, 
            "lpm_cps_stale": 12.0, 
            "lpm_slots": [True] * 9, 
            "lpm_mode": "hold",
            "dp_active": False,
            "drop_protect": [False] * 9,
            "auto_garda": False, 
            "garda_interval": 500,
            "lpm_wtap": False, 
            "lpm_wtap_ms": 500,
            "legit_active": False, 
            "legit_cps": 10.0, 
            "legit_variance": 30, 
            "legit_jitter": False, 
            "legit_jitter_str": 2, 
            "legit_jitter_smooth": False,
            "legit_jitter_smooth_str": 2,
            "legit_fatigue": False,
            "legit_esports": False,
            "legit_esports_profile": 0,
            "legit_slots": [True] * 9, 
            "legit_mode": "hold",
            "legit_garda": False, 
            "legit_garda_int": 500,
            "legit_wtap": False, 
            "legit_wtap_ms": 500,
            "ppm_active": False, 
            "ppm_cps": 30.0, 
            "ppm_slots": [True] * 9, 
            "ppm_mode": "hold", 
            "ppm_bind": 'f',
            "slot_binds": {},
            "sys_binds": {
                "inv": "e", 
                "chat": "t", 
                "cmd": "/", 
                "drop": "q", 
                "mc_real_drop": "[", 
                "sneak": "shift"
            },
            "track_inv": True, 
            "custom_window": "",
            "mining": {
                "bind_533": "", 
                "bind_633": "", 
                "bind_leaves": "",
                "pickaxe_slot": 1, 
                "food_slot": 9, 
                "food_interval": 10.0,
                "leaves_slot": 2, 
                "shears_slot": 1, 
                "leaves_repair_time": 5.0,
                "commands": [], 
                "cmd_delay": 40,
                "mode_633": "up", 
                "width": 8, 
                "depth": 3, 
                "length": 8, 
                "sneak": False
            },
            "chat_macros": [],
            "chat_macro_delay": 40,
            "auto": {
                "pearl_bind": "", "pearl_slot": 2, "pearl_delay": 50,
                "snowball_bind": "", "snowball_slot": 3, "snowball_delay": 50,
                "rod_bind": "", "rod_slot": 4, "rod_delay": 150,
                "water_bind": "", "water_slot": 5, "water_delay": 50, "water_look": 800,
                "punch_bind": "", "punch_slot": 6, "punch_delay": 350,
                "lag_bind": "", "lag_time": 3,
                "vescape_bind": "", "vescape_pickaxe_slot": 1, "vescape_block_slot": 2, "vescape_time": 200,
                "eat_bind": "", "eat_slot": 9, "eat_val1": 20, "eat_val2": 150, "eat_time": 2500,
                "armor_bind": "", "requeue_bind": "", "requeue_cmd": "/play solo_normal"
            }
        }

        self.kb_listener = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
        self.mouse_listener = mouse.Listener(on_click=self.on_mouse_click, on_scroll=self.on_mouse_scroll)
        
        self.kb_listener.start()
        self.mouse_listener.start()

        for target in [
            self.lpm_loop, 
            self.ppm_loop, 
            self.focus_watcher, 
            self.mining_core_loop, 
            self.mining_movement_loop, 
            self.vescape_loop
        ]:
            threading.Thread(target=target, daemon=True).start()

    def play_sound(self, snd_type):
        try:
            if snd_type == "on": winsound.Beep(1000, 150)
            elif snd_type == "off": winsound.Beep(500, 150)
            elif snd_type == "special": 
                winsound.Beep(800, 100); winsound.Beep(1200, 100)
        except: pass

    def is_minecraft_check(self):
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd: return False
            title = win32gui.GetWindowText(hwnd).lower()
            valid_names = [
                "minecraft", "blazingpack", "lunar", 
                "badlion", "feather", "labymod", "salwyrr"
            ]
            custom_win = self.settings.get("custom_window", "").strip().lower()
            if custom_win: valid_names.append(custom_win)
            return any(name in title for name in valid_names if name)
        except: 
            return False

    def release_all_hardware(self):
        try:
            keys_to_release = [0x57, 0x41, 0x53, 0x44, win32con.VK_SPACE, win32con.VK_SHIFT, win32con.VK_CONTROL]
            for k in keys_to_release:
                win32api.keybd_event(k, 0, win32con.KEYEVENTF_KEYUP, 0)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
        except: pass

    def focus_watcher(self):
        while self.running:
            try:
                was_focused = self.is_mc_focused
                self.is_mc_focused = self.is_minecraft_check()  
                
                if not self.is_mc_focused:
                    self.physical_lpm_held = False
                    self.physical_ppm_held = False
                    self.ppm_bind_pressed = False
                    self.ppm_toggle_active = False
                    self.lpm_toggle_active = False
                    self.mining_active = False
                    self.mining_mode = 0
                    self.vescape_active = False
                    self.in_chat = False
                    self.in_eq = False
                    self.pressed_keys.clear()  
                    self.mining_sneak_active = False
                    
                    if getattr(self, "garda_active", False):
                        self.garda_active = False
                        
                    if was_focused:
                        self.release_all_hardware() 
            except Exception as e:
                logging.error(f"Focus loop err: {e}")
            time.sleep(0.1)

    def raw_click(self, button="left"):
        with self.click_lock:
            try:
                if button == "left":
                    self.injected_lpm_down += 1
                    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                    time.sleep(0.002)
                    self.injected_lpm_up += 1
                    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                elif button == "right":
                    self.injected_ppm_down += 1
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                    time.sleep(0.015)
                    self.injected_ppm_up += 1
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
            except Exception: pass

    def press_key_raw(self, key_str, hold_time=0.05):
        try:
            k = key_str.lower()
            if len(k) == 1: 
                self.kb_ctrl.press(k)
                time.sleep(hold_time)
                self.kb_ctrl.release(k)
            else:
                vk = getattr(keyboard.Key, k, None)
                if vk: 
                    self.kb_ctrl.press(vk)
                    time.sleep(hold_time)
                    self.kb_ctrl.release(vk)
        except Exception: pass

    def select_slot_by_number(self, target_slot):
        if target_slot < 1 or target_slot > 9: return
        for key, slot_num in self.settings["slot_binds"].items():
            if slot_num == target_slot and not key.startswith("xbutton"):
                self.press_key_raw(key)
                self.active_slot = target_slot
                return
        self.press_key_raw(str(target_slot))
        self.active_slot = target_slot

    def toggle_sneak(self, state):
        if state == self.mining_sneak_active: return
        try:
            k = self.settings["sys_binds"]["sneak"].lower()
            vk = getattr(keyboard.Key, k, None)
            if state:
                if vk: self.kb_ctrl.press(vk)
                elif len(k) == 1: self.kb_ctrl.press(k)
            else:
                if vk: self.kb_ctrl.release(vk)
                elif len(k) == 1: self.kb_ctrl.release(k)
            self.mining_sneak_active = state
        except Exception: pass

    def interruptible_sleep(self, duration, condition_func):
        end_time = time.perf_counter() + duration
        while time.perf_counter() < end_time:
            if not condition_func(): return False
            time.sleep(0.01)
        return True

    def _threaded_exec_auto(self, a_type):
        if not self.action_lock.acquire(blocking=False): return
        try:
            self.exec_auto(a_type)
        finally:
            self.action_lock.release()

    def exec_auto(self, a_type):
        s = self.settings["auto"]
        prev_slot = self.active_slot
        
        try:
            if a_type == "pearl":
                self.select_slot_by_number(s["pearl_slot"])
                time.sleep(0.05)
                self.raw_click("right")
                time.sleep(s["pearl_delay"] / 1000.0)
                self.select_slot_by_number(prev_slot)
                
            elif a_type == "snowball":
                self.select_slot_by_number(s["snowball_slot"])
                time.sleep(0.05)
                self.raw_click("right")
                time.sleep(s["snowball_delay"] / 1000.0)
                self.select_slot_by_number(prev_slot)
                
            elif a_type == "rod":
                self.select_slot_by_number(s["rod_slot"])
                time.sleep(0.05)
                self.raw_click("right")
                time.sleep(s["rod_delay"] / 1000.0)
                self.select_slot_by_number(prev_slot)
                
            elif a_type == "water":
                look_dist = s["water_look"]
                for _ in range(4): 
                    win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 0, look_dist, 0, 0)
                    time.sleep(0.01)
                time.sleep(0.02)
                self.select_slot_by_number(s["water_slot"])
                time.sleep(0.05)
                self.raw_click("right")
                time.sleep(s["water_delay"] / 1000.0)
                self.raw_click("right")
                time.sleep(0.05)
                for _ in range(4): 
                    win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 0, -look_dist, 0, 0)
                    time.sleep(0.01)
                self.select_slot_by_number(prev_slot)
                
            elif a_type == "punch":
                self.select_slot_by_number(s["punch_slot"])
                time.sleep(0.05)
                win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                time.sleep(s["punch_delay"] / 1000.0)
                win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                time.sleep(0.05)
                self.select_slot_by_number(prev_slot)
                
            elif a_type == "lag":
                os.system('netsh advfirewall firewall add rule name="KeriLag" dir=out action=block enable=yes >nul 2>&1')
                time.sleep(s["lag_time"])
                os.system('netsh advfirewall firewall delete rule name="KeriLag" >nul 2>&1')
                
            elif a_type == "eat":
                self.select_slot_by_number(s["eat_slot"])
                time.sleep(0.1) 
                drop_key = self.settings["sys_binds"]["mc_real_drop"] if self.settings.get("dp_active") else self.settings["sys_binds"]["drop"]
                if drop_key: self.press_key_raw(drop_key, 0.05)
                time.sleep(s["eat_val1"] / 1000.0)
                with self.click_lock:
                    self.injected_ppm_down += 1
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                time.sleep(s["eat_val2"] / 1000.0)
                with self.click_lock:
                    self.injected_ppm_up += 1
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                time.sleep(s["eat_time"] / 1000.0)
                self.select_slot_by_number(prev_slot)

            elif a_type == "armor":
                for _ in range(4):
                    with self.click_lock:
                        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                        time.sleep(0.015)
                        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                    time.sleep(0.05)

            elif a_type == "requeue":
                self.press_key_raw(self.settings["sys_binds"]["chat"], 0.05)
                time.sleep(0.1)
                for char in s.get("requeue_cmd", "/play solo_normal"):
                    self.kb_ctrl.type(char)
                    time.sleep(0.01)
                time.sleep(0.05)
                self.kb_ctrl.press(keyboard.Key.enter)
                time.sleep(0.02)
                self.kb_ctrl.release(keyboard.Key.enter)

        except Exception as e:
            logging.error(f"Exec auto err: {e}")

    def vescape_loop(self):
        while self.running:
            if self.vescape_active and self.global_enabled and self.is_mc_focused:
                try:
                    s = self.settings["auto"]
                    win32api.keybd_event(win32con.VK_SHIFT, 0, win32con.KEYEVENTF_KEYUP, 0)
                    
                    self.select_slot_by_number(s["vescape_pickaxe_slot"])
                    time.sleep(0.05)
                    for _ in range(5): 
                        if not self.vescape_active: break
                        win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 0, -30000, 0, 0)
                        time.sleep(0.01)
                    time.sleep(0.05)
                    if not self.vescape_active: continue
                    with self.click_lock:
                        self.injected_lpm_down += 1
                        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                    self.interruptible_sleep(s["vescape_time"] / 1000.0, lambda: self.vescape_active)
                    with self.click_lock:
                        self.injected_lpm_up += 1
                        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                    if not self.vescape_active: continue
                    time.sleep(0.05)
                    for _ in range(5): 
                        if not self.vescape_active: break
                        win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 0, 30000, 0, 0)
                        time.sleep(0.01)
                    if not self.vescape_active: continue
                    time.sleep(0.05)
                    self.select_slot_by_number(s["vescape_block_slot"])
                    time.sleep(0.05)
                    self.kb_ctrl.press(keyboard.Key.space)
                    time.sleep(0.05)
                    self.raw_click("right")
                    time.sleep(0.05)
                    self.kb_ctrl.release(keyboard.Key.space)
                    self.interruptible_sleep(0.1, lambda: self.vescape_active)
                except Exception as e: logging.error(f"V-Escape err: {e}")
            else: time.sleep(0.05)

    def execute_eating(self):
        try:
            self.mining_paused = True
            self.toggle_sneak(False)
            time.sleep(0.2)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0) 
            self.select_slot_by_number(self.settings["mining"]["food_slot"])
            time.sleep(0.2)
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
            self.interruptible_sleep(5.0, lambda: self.mining_active)
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
            time.sleep(0.2)
            self.select_slot_by_number(self.settings["mining"]["pickaxe_slot"]) 
            time.sleep(0.2)
            self.last_food_time = time.perf_counter()
            self.mining_paused = False
            if self.mining_active and self.settings["mining"]["sneak"]: self.toggle_sneak(True)
        except Exception: self.mining_paused = False

    def execute_command(self, cmd_text):
        if not self.is_minecraft_check(): return 
        if self.mining_paused: return
        try:
            self.mining_paused = True
            self.toggle_sneak(False)
            time.sleep(0.2)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
            time.sleep(0.1)
            self.press_key_raw(self.settings["sys_binds"]["chat"], 0.1)
            time.sleep(0.4) 
            cmd_delay = self.settings["mining"].get("cmd_delay", 40) / 1000.0
            for char in cmd_text: 
                self.kb_ctrl.type(char)
                time.sleep(cmd_delay)
            time.sleep(0.2)
            self.kb_ctrl.press(keyboard.Key.enter)
            time.sleep(0.05)
            self.kb_ctrl.release(keyboard.Key.enter)
            self.interruptible_sleep(3.0, lambda: self.mining_active)
            self.mining_paused = False
            if self.mining_active and self.settings["mining"]["sneak"]: self.toggle_sneak(True)
        except Exception: self.mining_paused = False

    def execute_quick_chat(self, cmd_text):
        if not self.is_minecraft_check(): return 
        if self.mining_paused: return
        try:
            self.mining_paused = True
            self.toggle_sneak(False)
            self.press_key_raw(self.settings["sys_binds"]["chat"], 0.02)
            time.sleep(0.05) 
            
            chat_speed = self.settings.get("chat_macro_delay", 50) / 1000.0
            for char in cmd_text: 
                self.kb_ctrl.type(char)
                time.sleep(chat_speed) 
            time.sleep(0.02)
            self.kb_ctrl.press(keyboard.Key.enter)
            time.sleep(0.02)
            self.kb_ctrl.release(keyboard.Key.enter)
            self.mining_paused = False
            if self.mining_active and self.settings["mining"]["sneak"]: self.toggle_sneak(True)
        except Exception: self.mining_paused = False

    def mining_core_loop(self):
        while self.running:
            try:
                if not self.global_enabled or not self.mining_active or not self.is_mc_focused:
                    if self.mining_active and not self.global_enabled:
                        self.mining_active = False
                        self.mining_mode = 0
                        self.toggle_sneak(False)
                    time.sleep(0.05)
                    continue

                curr = time.perf_counter()
                
                if (curr - self.last_afk_jump) > 270.0 and not self.mining_paused:
                    self.kb_ctrl.press(keyboard.Key.space)
                    time.sleep(0.1)
                    self.kb_ctrl.release(keyboard.Key.space)
                    self.last_afk_jump = time.perf_counter()
                
                if self.mining_mode in [1, 2]:
                    if not self.mining_paused:
                        f_int = self.settings["mining"]["food_interval"] * 60.0
                        if f_int > 0 and (curr - self.last_food_time) >= f_int:
                            self.execute_eating()
                            curr = time.perf_counter()

                        for i, cmd_obj in enumerate(self.settings["mining"]["commands"]):
                            if not cmd_obj["active"] or not cmd_obj["cmd"].strip() or cmd_obj["interval"] <= 0: continue
                            cid = f"cmd_{i}"
                            if cid not in self.last_cmds_time: self.last_cmds_time[cid] = curr
                            if (curr - self.last_cmds_time[cid]) >= (cmd_obj["interval"] * 60.0):
                                self.execute_command(cmd_obj["cmd"])
                                self.last_cmds_time[cid] = time.perf_counter()
                                curr = time.perf_counter()
                    
                    if not self.mining_paused:
                        self.injected_lpm_down += 1
                        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                        time.sleep(0.05)
                    else: time.sleep(0.1)

                elif self.mining_mode == 3:
                    if not self.mining_paused:
                        r_int = self.settings["mining"]["leaves_repair_time"] * 60.0
                        if r_int > 0 and (curr - self.last_leaves_repair_time) >= r_int:
                            self.execute_command("/repair")
                            self.last_leaves_repair_time = time.perf_counter()
                            continue

                        self.select_slot_by_number(self.settings["mining"]["leaves_slot"])
                        time.sleep(0.05)
                        self.raw_click("right")
                        time.sleep(0.05)
                        
                        if not self.mining_active or self.mining_paused: continue
                        self.select_slot_by_number(self.settings["mining"]["shears_slot"])
                        time.sleep(0.05)
                        
                        with self.click_lock:
                            self.injected_lpm_down += 1
                            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                            time.sleep(0.08)
                            self.injected_lpm_up += 1
                            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                        time.sleep(0.05)
                    else: time.sleep(0.1)
            except Exception as e:
                logging.error(f"Mining core err: {e}")
                time.sleep(0.1)

    def hold_walk_key(self, key, seconds):
        if not self.mining_active or self.mining_mode != 2: return
        try:
            self.kb_ctrl.press(key)
            self.interruptible_sleep(seconds, lambda: self.mining_active and self.mining_mode == 2 and not self.mining_paused)
            self.kb_ctrl.release(key)
        except Exception: pass

    def mining_movement_loop(self):
        bt = 0.2316 
        while self.running:
            try:
                if not self.global_enabled or not self.mining_active or self.mining_mode != 2 or not self.is_mc_focused:
                    time.sleep(0.1)
                    continue

                m = self.settings["mining"]
                if m["mode_633"] == "up":
                    self.hold_walk_key('a', m["width"] * bt)
                    if not self.mining_active: continue
                    self.hold_walk_key('w', m["depth"] * bt)
                    if not self.mining_active: continue
                    self.hold_walk_key('d', m["width"] * bt)
                    if not self.mining_active: continue
                    self.hold_walk_key('s', m["depth"] * bt)
                
                elif m["mode_633"] == "forward":
                    self.hold_walk_key('a', m["length"] * bt)
                    if not self.mining_active: continue
                    self.hold_walk_key('d', m["length"] * bt)
            except Exception as e:
                logging.error(f"Mining mov err: {e}")
                time.sleep(0.1)

    def inject_legit_click(self, combat_duration=0.0):
        s = self.settings
        if s.get("legit_esports"):
            prof = s.get("legit_esports_profile", 0)
            if prof == 0: base_cps, base_var = 14.0, 40.0
            elif prof == 1: base_cps, base_var = 12.0, 20.0
            else: base_cps, base_var = 9.0, 15.0
        else:
            base_cps = s["legit_cps"]
            base_var = s["legit_variance"]
            
        if s.get("legit_fatigue") and combat_duration > 2.0:
            fatigue_factor = min(1.0, (combat_duration - 2.0) / 10.0)
            base_cps = base_cps * (1.0 - (0.2 * fatigue_factor))
            base_var = base_var * (1.0 + (0.5 * fatigue_factor))

        base_cps = max(1.0, base_cps)
        td = 1.0 / base_cps
        delay = max(0.01, min(random.gauss(td, td * (base_var/100.0)), td * 2.5))
        d_time = max(0.005, min(random.gauss(0.025, 0.01), delay * 0.7))

        if s["legit_jitter"] and not s.get("legit_jitter_smooth"):
            px = s["legit_jitter_str"]
            dx = max(-px, min(px, int(random.gauss(0, px/1.5))))
            dy = max(-px, min(px, int(random.gauss(0, px/1.5))))
            if dx != 0 or dy != 0: 
                try: win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, dx, dy, 0, 0)
                except: pass
                
        elif s.get("legit_jitter_smooth"):
            px = s.get("legit_jitter_smooth_str", 2)
            target_dx = random.gauss(0, px/1.0)
            target_dy = random.gauss(0, px/1.0)
            
            dx = int((getattr(self, 'last_jitter_dx', 0) * 0.3 + target_dx * 0.7))
            dy = int((getattr(self, 'last_jitter_dy', 0) * 0.3 + target_dy * 0.7))
            
            dx = max(-px, min(px, dx))
            dy = max(-px, min(px, dy))
            self.last_jitter_dx = dx
            self.last_jitter_dy = dy
            
            if dx != 0 or dy != 0: 
                try: win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, dx, dy, 0, 0)
                except: pass

        with self.click_lock:
            try:
                self.injected_lpm_down += 1
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            except: pass
        time.sleep(d_time)
        with self.click_lock:
            try:
                self.injected_lpm_up += 1
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
            except: pass
            
        return delay - d_time

    def lpm_loop(self):
        while self.running:
            try:
                if not self.global_enabled or self.mining_active or self.vescape_active:
                    time.sleep(0.01) 
                    continue

                s = self.settings
                is_legit = s["legit_active"]
                is_blatant = s["lpm_active"]

                if not is_legit and not is_blatant:
                    self.was_lpm_active = False
                    time.sleep(0.01)
                    continue

                mode = s["legit_mode"] if is_legit else s["lpm_mode"]
                slots = s["legit_slots"] if is_legit else s["lpm_slots"]

                is_active = self.lpm_toggle_active if mode == "toggle" else self.physical_lpm_held

                if not is_active:
                    self.was_lpm_active = False
                    time.sleep(0.01)
                    continue

                shift = (win32api.GetAsyncKeyState(win32con.VK_SHIFT) & 0x8000) > 0
                blocked = self.in_chat or self.in_eq
                combat = not blocked and slots[self.active_slot - 1]
                inv_fast = blocked and shift
                
                if (combat or inv_fast) and self.is_mc_focused:
                    first_hit = not self.was_lpm_active
                    self.was_lpm_active = True
                    curr = time.perf_counter()
                    
                    if first_hit: self.combat_start_time = curr
                    combat_duration = curr - getattr(self, 'combat_start_time', curr)
                    
                    do_block = False
                    g_en = s.get("legit_garda") if is_legit else s.get("auto_garda")
                    if combat and g_en and not self.physical_ppm_held:
                        t_int = s.get("legit_garda_int" if is_legit else "garda_interval", 500) / 1000.0
                        if first_hit or (curr - self.last_block_time >= max(0.1, random.gauss(t_int, 0.05))):
                            do_block = True
                            self.last_block_time = curr

                    do_wtap = False
                    w_en = s.get("legit_wtap") if is_legit else s.get("lpm_wtap")
                    if combat and w_en:
                        t_w = s.get("legit_wtap_ms" if is_legit else "lpm_wtap_ms", 500) / 1000.0
                        if curr - self.last_wtap_time >= max(0.1, random.gauss(t_w, 0.05)):
                            do_wtap = True
                            self.last_wtap_time = curr

                    if do_block:
                        with self.click_lock:
                            try:
                                self.injected_ppm_down += 1
                                win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                            except: pass
                        time.sleep(max(0.01, random.gauss(0.025, 0.005)))
                        
                    if do_wtap:
                        try:
                            win32api.keybd_event(0x57, 0, win32con.KEYEVENTF_KEYUP, 0) 
                            time.sleep(0.02)
                            win32api.keybd_event(0x57, 0, 0, 0) 
                        except: pass

                    if is_legit:
                        sleep_time = self.inject_legit_click(combat_duration)
                    else:
                        self.raw_click("left")
                        sleep_time = 1.0 / s["lpm_cps_stale"]

                    if do_block:
                        with self.click_lock:
                            try:
                                self.injected_ppm_up += 1
                                win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                            except: pass

                    end_t = time.perf_counter() + sleep_time
                    while time.perf_counter() < end_t:
                        if mode == "hold" and not self.physical_lpm_held: break 
                        if mode == "toggle" and not self.lpm_toggle_active: break
                        time.sleep(0.0005) 
                else: 
                    self.was_lpm_active = False
                    time.sleep(0.01)
            except Exception as e:
                logging.error(f"LPM Loop err: {e}")
                time.sleep(0.01)

    def ppm_loop(self):
        while self.running:
            try:
                if not self.global_enabled or not self.settings["ppm_active"] or self.mining_active or self.vescape_active:
                    time.sleep(0.01)
                    continue

                active = self.ppm_toggle_active if self.settings["ppm_mode"] == "toggle" else self.ppm_bind_pressed

                if active and not (self.in_chat or self.in_eq) and self.settings["ppm_slots"][self.active_slot - 1] and self.is_mc_focused:
                    self.raw_click("right")
                    end_t = time.perf_counter() + (1.0 / self.settings["ppm_cps"])
                    while time.perf_counter() < end_t:
                        if self.settings["ppm_mode"] == "hold" and not self.ppm_bind_pressed: break
                        if self.settings["ppm_mode"] == "toggle" and not self.ppm_toggle_active: break
                        time.sleep(0.0005)
                else: 
                    time.sleep(0.01)
            except Exception as e:
                logging.error(f"PPM Loop err: {e}")
                time.sleep(0.01)

    def get_key_name(self, key):
        try:
            if hasattr(key, 'vk') and key.vk is not None:
                vk = key.vk
                if 48 <= vk <= 57: return chr(vk) 
                if 65 <= vk <= 90: return chr(vk).lower() 
                if 96 <= vk <= 105: return f"numpad{vk - 96}" 
                if 112 <= vk <= 135: return f"f{vk - 111}" 
                    
            if hasattr(key, 'name') and key.name: 
                return key.name.lower().replace("media_", "")
            if hasattr(key, 'char') and key.char: 
                return key.char.lower()
        except: 
            pass
        return str(key).replace("'", "").lower()

    def debounce_check(self, action_name, cooldown=0.4): 
        now = time.perf_counter()
        if now - self.last_toggle_times.get(action_name, 0) > cooldown:
            self.last_toggle_times[action_name] = now
            return True
        return False

    def on_mouse_scroll(self, x, y, dx, dy):
        try:
            if not self.is_minecraft_check():
                return
                
            if not (self.in_chat or self.in_eq) and self.is_mc_focused:
                if dy > 0: self.active_slot = self.active_slot - 1 if self.active_slot > 1 else 9
                elif dy < 0: self.active_slot = self.active_slot + 1 if self.active_slot < 9 else 1
        except Exception as e:
            logging.error(f"Mouse scroll err: {e}")

    def on_mouse_click(self, x, y, button, pressed):
        try:
            if not self.is_minecraft_check():
                return
                
            bn = ""
            if button == mouse.Button.left:
                bn = "lbutton"
                if pressed:
                    if self.injected_lpm_down > 0: 
                        self.injected_lpm_down -= 1
                        return
                    self.physical_lpm_held = True
                else:
                    if self.injected_lpm_up > 0: 
                        self.injected_lpm_up -= 1
                        return
                    self.physical_lpm_held = False
                    
                if pressed and self.settings["lpm_mode"] == "toggle" and not (self.in_chat or self.in_eq) and self.is_mc_focused:
                    if self.debounce_check("lpm_toggle", 0.3):
                        self.lpm_toggle_active = not self.lpm_toggle_active
                        
            elif button == mouse.Button.right:
                bn = "rbutton"
                if pressed:
                    if self.injected_ppm_down > 0: 
                        self.injected_ppm_down -= 1
                        return
                    self.physical_ppm_held = True
                else:
                    if self.injected_ppm_up > 0: 
                        self.injected_ppm_up -= 1
                        return
                    self.physical_ppm_held = False
                    
            elif button == mouse.Button.middle: bn = "mbutton"
            elif button == mouse.Button.x1: bn = "xbutton1"
            elif button == mouse.Button.x2: bn = "xbutton2"
            
            if pressed and not (self.in_chat or self.in_eq) and self.is_mc_focused:
                if bn in self.settings["slot_binds"]:
                    self.active_slot = self.settings["slot_binds"][bn]
                    
                auto = self.settings["auto"]

                if bn == auto.get("garda_bind"):
                    if self.debounce_check("auto_garda", 0.4):
                        self.garda_active = not getattr(self, "garda_active", False)
                        if self.garda_active: win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                        else: win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)

                if bn == auto.get("lag_bind") and self.debounce_check("auto_lag", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("lag",), daemon=True).start()
                if bn == auto.get("eat_bind") and self.debounce_check("auto_eat", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("eat",), daemon=True).start()
                if bn == auto.get("rod_bind") and self.debounce_check("auto_rod", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("rod",), daemon=True).start()
                if bn == auto.get("water_bind") and self.debounce_check("auto_water", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("water",), daemon=True).start()
                if bn == auto.get("punch_bind") and self.debounce_check("auto_punch", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("punch",), daemon=True).start()
                if bn == auto.get("armor_bind") and self.debounce_check("auto_armor", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("armor",), daemon=True).start()
                if bn == auto.get("requeue_bind") and self.debounce_check("auto_requeue", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("requeue",), daemon=True).start()
                    
                if bn == auto.get("pearl_bind") and self.debounce_check("auto_pearl", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("pearl",), daemon=True).start()
                if bn == auto.get("snowball_bind") and self.debounce_check("auto_snowball", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("snowball",), daemon=True).start()

                if bn == auto.get("vescape_bind"):
                    if self.vescape_active:
                        self.vescape_active = False
                        self.last_toggle_times["vescape_toggle"] = time.perf_counter()
                        self.play_sound("off")
                    else:
                        if self.debounce_check("vescape_toggle", 0.3): 
                            self.vescape_active = True
                            self.play_sound("special")

                for cm in self.settings["chat_macros"]:
                    if bn == cm["bind"] and cm["bind"] != "" and cm["cmd"].strip() != "":
                        if self.debounce_check(f"chat_macro_{bn}", 1.0):
                            threading.Thread(target=self.execute_quick_chat, args=(cm["cmd"],), daemon=True).start()

                m_set = self.settings["mining"]
                if self.global_enabled:
                    for mode_id, bind_key in [(1, "bind_533"), (2, "bind_633"), (3, "bind_leaves")]:
                        if bn == m_set.get(bind_key):
                            if self.mining_active and self.mining_mode == mode_id:
                                self.mining_active = False
                                self.mining_mode = 0
                                self.toggle_sneak(False)
                                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                                self.last_toggle_times[f"{bind_key}_toggle"] = time.perf_counter()
                                self.play_sound("off")
                            else:
                                if self.debounce_check(f"{bind_key}_toggle", 0.3):
                                    self.mining_active = True
                                    self.mining_mode = mode_id
                                    self.last_food_time = time.perf_counter()
                                    self.last_afk_jump = time.perf_counter()
                                    self.last_cmds_time = {}
                                    self.last_leaves_repair_time = time.perf_counter()
                                    self.play_sound("special")
                                    if m_set.get("sneak") and mode_id in [1, 2]: self.toggle_sneak(True)

            if bn == self.settings["ppm_bind"]:
                if pressed:
                    if self.settings["ppm_mode"] == "toggle":
                        if self.debounce_check("ppm_toggle", 0.3):
                            self.ppm_toggle_active = not self.ppm_toggle_active
                    elif self.settings["ppm_mode"] == "hold":
                        self.ppm_bind_pressed = True
                else:
                    if self.settings["ppm_mode"] == "hold":
                        self.ppm_bind_pressed = False
        except Exception as e: 
            logging.error(f"Mouse click err: {e}")

    def on_press(self, key):
        try:
            kn = self.get_key_name(key)
            sys_b = self.settings["sys_binds"]
            if not kn: return

            if kn == self.settings.get("panic_bind"): 
                self.release_all_hardware()
                os._exit(0)
            if kn == self.settings.get("hide_bind") and self.debounce_check("hide_toggle", 0.5): 
                self.gui_hide_toggle = True
                return

            if not self.is_minecraft_check():
                return

            if self.settings.get("dp_active", False):
                if kn == sys_b.get("drop") and self.is_mc_focused and not self.in_chat and not self.in_eq:
                    if not self.settings.get("drop_protect", [False]*9)[self.active_slot - 1]:
                        mc_drop = sys_b.get("mc_real_drop")
                        if mc_drop: self.press_key_raw(mc_drop, 0.05)
                    return 

            if key == keyboard.Key.esc or key == keyboard.Key.enter:
                self.pressed_keys.clear() 
                self.in_chat = False
                self.in_eq = False
                self.physical_lpm_held = False
                self.physical_ppm_held = False
                self.ppm_bind_pressed = False
                self.ppm_toggle_active = False
                self.lpm_toggle_active = False
                
                if not self.mining_paused:
                    self.vescape_active = False
                    self.mining_active = False
                    self.mining_mode = 0
                
                if self.garda_active:
                    self.garda_active = False
                    try: win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                    except: pass
                
            elif kn == sys_b.get("inv") and self.settings.get("track_inv", True):
                if self.debounce_check("inv_tracker", 0.2) and not self.in_chat: 
                    self.in_eq = not self.in_eq
                        
            elif kn in [sys_b.get("chat"), sys_b.get("cmd"), "/", "t"] and self.is_mc_focused: 
                if not self.in_eq: 
                    self.in_chat = True 
                    self.pressed_keys.clear() 

            if kn in self.pressed_keys: return 
            self.pressed_keys.add(kn)

            if kn == self.settings["ppm_bind"]:
                if self.settings["ppm_mode"] == "toggle":
                    if self.debounce_check("ppm_toggle_key", 0.3): self.ppm_toggle_active = not self.ppm_toggle_active
                else: self.ppm_bind_pressed = True

            if not (self.in_chat or self.in_eq) and self.is_mc_focused:
                if kn in self.settings["slot_binds"]: self.active_slot = self.settings["slot_binds"][kn]
                    
                auto = self.settings["auto"]
                
                if kn == auto.get("garda_bind") and self.debounce_check("auto_garda", 0.4):
                    self.garda_active = not getattr(self, "garda_active", False)
                    if self.garda_active: win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                    else: win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                
                if kn == auto.get("lag_bind") and self.debounce_check("auto_lag", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("lag",), daemon=True).start()
                if kn == auto.get("eat_bind") and self.debounce_check("auto_eat", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("eat",), daemon=True).start()
                if kn == auto.get("rod_bind") and self.debounce_check("auto_rod", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("rod",), daemon=True).start()
                if kn == auto.get("water_bind") and self.debounce_check("auto_water", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("water",), daemon=True).start()
                if kn == auto.get("punch_bind") and self.debounce_check("auto_punch", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("punch",), daemon=True).start()
                if kn == auto.get("armor_bind") and self.debounce_check("auto_armor", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("armor",), daemon=True).start()
                if kn == auto.get("requeue_bind") and self.debounce_check("auto_requeue", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("requeue",), daemon=True).start()
                    
                if kn == auto.get("pearl_bind") and self.debounce_check("auto_pearl", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("pearl",), daemon=True).start()
                if kn == auto.get("snowball_bind") and self.debounce_check("auto_snowball", 0.4): threading.Thread(target=self._threaded_exec_auto, args=("snowball",), daemon=True).start()

                for cm in self.settings["chat_macros"]:
                    if kn == cm["bind"] and cm["bind"] != "" and cm["cmd"].strip() != "":
                        if self.debounce_check(f"chat_macro_{kn}", 1.0):
                            threading.Thread(target=self.execute_quick_chat, args=(cm["cmd"],), daemon=True).start()

            if kn == self.settings["global_bind"]:
                if self.global_enabled:
                    self.global_enabled = False
                    self.mining_active = False
                    self.mining_mode = 0
                    self.toggle_sneak(False)
                    self.vescape_active = False
                    self.physical_lpm_held = False
                    self.physical_ppm_held = False
                    self.ppm_toggle_active = False
                    self.lpm_toggle_active = False
                    try: win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                    except: pass
                    self.last_toggle_times["global_toggle"] = time.perf_counter()
                    self.play_sound("off")
                else:
                    if self.debounce_check("global_toggle", 0.3): 
                        self.global_enabled = True
                        self.play_sound("on")
            
            m_set = self.settings["mining"]
            if self.global_enabled and self.is_mc_focused and not (self.in_chat or self.in_eq):
                for mode_id, bind_key in [(1, "bind_533"), (2, "bind_633"), (3, "bind_leaves")]:
                    if kn == m_set.get(bind_key):
                        if self.mining_active and self.mining_mode == mode_id:
                            self.mining_active = False
                            self.mining_mode = 0
                            self.toggle_sneak(False)
                            try: win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                            except: pass
                            self.last_toggle_times[f"{bind_key}_toggle"] = time.perf_counter()
                            self.play_sound("off")
                        else:
                            if self.debounce_check(f"{bind_key}_toggle", 0.3):
                                self.mining_active = True
                                self.mining_mode = mode_id
                                self.last_food_time = time.perf_counter()
                                self.last_afk_jump = time.perf_counter()
                                self.last_cmds_time = {}
                                self.last_leaves_repair_time = time.perf_counter()
                                self.play_sound("special")
                                if m_set.get("sneak") and mode_id in [1, 2]: self.toggle_sneak(True)

        except Exception as e: 
            logging.error(f"Kb press err: {e}")

    def on_release(self, key):
        try:
            kn = self.get_key_name(key)
            if kn in self.pressed_keys: self.pressed_keys.remove(kn)
            if kn == self.settings["ppm_bind"] and self.settings["ppm_mode"] != "toggle": self.ppm_bind_pressed = False
        except Exception as e: 
            logging.error(f"Kb rel err: {e}")

if __name__ == "__main__":
    MacroEngine()
    while True: 
        time.sleep(1)