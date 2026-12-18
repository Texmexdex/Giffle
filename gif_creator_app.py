import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk, ImageEnhance, ImageOps
import os
import json
import importlib
import sys
import cv2 
import numpy as np 

# --- Theme Colors ---
BG_COLOR = "#2E1A47"
FG_COLOR = "#E0E0E0"
ACCENT_COLOR = "#4A2A6A"
SELECT_BG_COLOR = "#6A3AA9"
BUTTON_BG_COLOR = "#5A3A8A"
BUTTON_FG_COLOR = "#FFFFFF"
ENTRY_BG_COLOR = "#3A2A5A"

THUMBNAIL_SIZE = (100, 100) 
GIF_PREVIEW_MAX_WIDTH = 320
EFFECTS_DIR = "effects"

class FrameAssemblerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced Frame Assembler & GIF Creator")
        self.root.geometry("1000x750")
        self.root.configure(bg=BG_COLOR)

        self.frames_list = []
        self.pil_images_for_gif_processing = []
        self.current_thumbnail_photo = None
        self.original_thumbnail_pil = None

        self.gif_player_frames = []
        self.gif_player_current_frame_index = 0
        self.gif_player_after_id = None
        self.gif_animation_delay = 100

        self.available_effects = {}
        self.global_effects_stack = []
        self.effect_param_widgets = {} 

        self.animation_type_var = tk.StringVar(value="None")
        self.generated_pil_frames = [] 
        self.using_generated_frames = False

        effects_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), EFFECTS_DIR)
        if effects_path not in sys.path:
            sys.path.insert(0, effects_path)
        if not os.path.exists(os.path.join(effects_path, "__init__.py")):
            try: 
                with open(os.path.join(effects_path, "__init__.py"), "w") as f:
                    f.write("# Effects package\n")
            except Exception as e:
                print(f"Warning: Could not create __init__.py in effects directory: {e}")

        self.load_available_effects()
        self.setup_styles()
        self.create_widgets()
        self.update_ui_states()
        self.update_gif_info()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def on_closing(self):
        self.stop_gif_animation()
        self.root.destroy()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', background=BG_COLOR, foreground=FG_COLOR, fieldbackground=ENTRY_BG_COLOR, bordercolor=ACCENT_COLOR)
        style.map('.', background=[('active', ACCENT_COLOR)], foreground=[('active', FG_COLOR)])
        style.configure("TFrame", background=BG_COLOR)
        style.configure("TLabel", background=BG_COLOR, foreground=FG_COLOR, padding=5)
        style.configure("TButton", background=BUTTON_BG_COLOR, foreground=BUTTON_FG_COLOR, padding=5, borderwidth=0)
        style.map("TButton", background=[('active', SELECT_BG_COLOR)], foreground=[('active', BUTTON_FG_COLOR)])
        style.configure("TEntry", fieldbackground=ENTRY_BG_COLOR, foreground=FG_COLOR, insertcolor=FG_COLOR, borderwidth=1, relief=tk.FLAT)
        style.configure("TCheckbutton", background=BG_COLOR, foreground=FG_COLOR, indicatorcolor=ACCENT_COLOR, padding=5)
        style.map("TCheckbutton", indicatorcolor=[('selected', SELECT_BG_COLOR), ('active', ACCENT_COLOR)], background=[('active', ACCENT_COLOR)])
        style.configure("TLabelframe", background=BG_COLOR, bordercolor=ACCENT_COLOR, relief=tk.GROOVE)
        style.configure("TLabelframe.Label", background=BG_COLOR, foreground=FG_COLOR)
        style.configure("Vertical.TScrollbar", background=BUTTON_BG_COLOR, troughcolor=ACCENT_COLOR, bordercolor=ACCENT_COLOR, arrowcolor=FG_COLOR)
        style.map("Vertical.TScrollbar", background=[('active', SELECT_BG_COLOR)], arrowcolor=[('pressed', FG_COLOR), ('!pressed', FG_COLOR)])
        style.configure("TCombobox", fieldbackground=ENTRY_BG_COLOR, background=BUTTON_BG_COLOR, foreground=FG_COLOR, arrowcolor=FG_COLOR, bordercolor=ACCENT_COLOR)
        style.map('TCombobox', fieldbackground=[('readonly', ENTRY_BG_COLOR)], selectbackground=[('readonly', SELECT_BG_COLOR)], selectforeground=[('readonly', FG_COLOR)])

        self.root.option_add("*Listbox*background", ENTRY_BG_COLOR)
        self.root.option_add("*Listbox*foreground", FG_COLOR)
        self.root.option_add("*Listbox*selectBackground", SELECT_BG_COLOR)
        self.root.option_add("*Listbox*selectForeground", FG_COLOR)
        self.root.option_add("*Listbox*borderwidth", 0)
        self.root.option_add("*Listbox*highlightThickness", 1)
        self.root.option_add("*Listbox*highlightBackground", ACCENT_COLOR)
        self.root.option_add("*Listbox*highlightColor", SELECT_BG_COLOR)

    def load_available_effects(self):
        self.available_effects.clear()
        if not os.path.isdir(EFFECTS_DIR):
            print(f"Warning: Effects directory '{EFFECTS_DIR}' not found.")
            return

        for filename in os.listdir(EFFECTS_DIR):
            if filename.endswith(".json"):
                filepath = os.path.join(EFFECTS_DIR, filename)
                try:
                    with open(filepath, 'r') as f: effect_def = json.load(f)
                    if all(k in effect_def for k in ("name", "module", "function")):
                        effect_key = filename[:-5]
                        self.available_effects[effect_key] = effect_def
                        importlib.import_module(effect_def["module"]) 
                    else: print(f"Warning: Invalid effect definition in {filename}")
                except Exception as e: print(f"Warning: Error loading effect {filename}: {e}")

    def create_widgets(self):
        main_paned_window = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_pane = ttk.Frame(main_paned_window, style="TFrame")
        main_paned_window.add(left_pane, weight=2)

        file_ops_frame = ttk.LabelFrame(left_pane, text="Frame Management", style="TLabelframe")
        file_ops_frame.pack(padx=5, pady=5, fill="x")
        self.load_button = ttk.Button(file_ops_frame, text="Load Frames", command=self.load_frames, style="TButton")
        self.load_button.pack(side="left", padx=5, pady=5)
        self.generate_frames_button = ttk.Button(file_ops_frame, text="Generate Frames...", command=self.open_generate_frames_dialog, style="TButton")
        self.generate_frames_button.pack(side="left", padx=5, pady=5)
        self.clear_button = ttk.Button(file_ops_frame, text="Clear All", command=self.clear_all, style="TButton")
        self.clear_button.pack(side="left", padx=5, pady=5)
        
        list_control_frame = ttk.Frame(left_pane, style="TFrame")
        list_control_frame.pack(padx=5, pady=5, fill="both", expand=True)
        list_frame = ttk.LabelFrame(list_control_frame, text="Frame Order", style="TLabelframe")
        list_frame.pack(side="left", fill="both", expand=True, padx=(0,5))
        self.listbox = tk.Listbox(list_frame, selectmode=tk.SINGLE, exportselection=False, relief=tk.FLAT)
        self.listbox.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.listbox.bind("<<ListboxSelect>>", self.on_listbox_select)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview, style="Vertical.TScrollbar")
        scrollbar.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        reorder_buttons_frame = ttk.Frame(list_frame, style="TFrame")
        reorder_buttons_frame.pack(side="left", fill="y", padx=5)
        self.up_button = ttk.Button(reorder_buttons_frame, text="Up", command=self.move_up, style="TButton")
        self.up_button.pack(pady=2, fill="x")
        self.down_button = ttk.Button(reorder_buttons_frame, text="Down", command=self.move_down, style="TButton")
        self.down_button.pack(pady=2, fill="x")
        self.remove_button = ttk.Button(reorder_buttons_frame, text="Remove", command=self.remove_selected, style="TButton")
        self.remove_button.pack(pady=2, fill="x")

        thumbnail_frame = ttk.LabelFrame(list_control_frame, text="Preview (with Global Effects)", style="TLabelframe")
        thumbnail_frame.pack(side="right", fill="y", padx=(5,0), pady=0) 
        self.thumbnail_label = ttk.Label(thumbnail_frame, background=ENTRY_BG_COLOR, anchor=tk.CENTER, style="TLabel")
        _empty_img = ImageTk.PhotoImage(Image.new('RGBA', THUMBNAIL_SIZE, (0,0,0,0)))
        self.thumbnail_label.configure(image=_empty_img)
        self.thumbnail_label.image = _empty_img 
        self.thumbnail_label.pack(padx=10, pady=10, expand=True, fill="both")


        right_pane = ttk.Frame(main_paned_window, style="TFrame")
        main_paned_window.add(right_pane, weight=1)

        animation_frame = ttk.LabelFrame(right_pane, text="Animation Techniques", style="TLabelframe")
        animation_frame.pack(padx=5, pady=5, fill="x")
        ttk.Label(animation_frame, text="Apply to Sequence:", style="TLabel").pack(side="left", padx=5, pady=5)
        animation_options = ["None", "Reverse", "Ping-Pong"]
        self.animation_dropdown = ttk.Combobox(animation_frame, textvariable=self.animation_type_var, values=animation_options, state="readonly", width=15, style="TCombobox")
        self.animation_dropdown.pack(side="left", padx=5, pady=5)

        global_effects_frame = ttk.LabelFrame(right_pane, text="Global Effects Stack (for GIF)", style="TLabelframe")
        global_effects_frame.pack(padx=5, pady=5, fill="x")
        effects_buttons_frame = ttk.Frame(global_effects_frame, style="TFrame")
        effects_buttons_frame.pack(fill="x", pady=(0,5))
        self.add_effect_button = ttk.Button(effects_buttons_frame, text="Add Effect...", command=self.open_add_effect_dialog, style="TButton")
        self.add_effect_button.pack(side="left", padx=5)
        self.remove_effect_button = ttk.Button(effects_buttons_frame, text="Remove Effect", command=self.remove_selected_global_effect, style="TButton")
        self.remove_effect_button.pack(side="left", padx=5)
        self.configure_effect_button = ttk.Button(effects_buttons_frame, text="Configure", command=self.configure_selected_global_effect, style="TButton")
        self.configure_effect_button.pack(side="left", padx=5)
        self.global_effects_listbox = tk.Listbox(global_effects_frame, selectmode=tk.SINGLE, exportselection=False, height=5)
        self.global_effects_listbox.pack(fill="x", expand=True, padx=5, pady=5)
        self.global_effects_listbox.bind("<<ListboxSelect>>", self.on_global_effect_select)

        gif_ops_frame = ttk.LabelFrame(right_pane, text="GIF Creation Options", style="TLabelframe")
        gif_ops_frame.pack(padx=5, pady=5, fill="x")
        ttk.Label(gif_ops_frame, text="Output Filename:", style="TLabel").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.output_name_entry = ttk.Entry(gif_ops_frame, width=25, style="TEntry")
        self.output_name_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.output_name_entry.insert(0, "animation.gif")
        ttk.Button(gif_ops_frame, text="Browse...", command=self.browse_output, style="TButton").grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Label(gif_ops_frame, text="Framerate (FPS):", style="TLabel").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.fps_var = tk.StringVar(value="10")
        self.fps_entry = ttk.Entry(gif_ops_frame, textvariable=self.fps_var, width=5, style="TEntry", validate="key", validatecommand=(self.root.register(self.validate_numeric), '%P'))
        self.fps_entry.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        self.fps_var.trace_add("write", lambda *args: self.update_gif_info())
        
        self.crossfade_var = tk.BooleanVar(value=False)
        self.crossfade_check = ttk.Checkbutton(gif_ops_frame, text="Enable Crossfade", variable=self.crossfade_var, style="TCheckbutton", command=self.on_crossfade_toggle)
        self.crossfade_check.grid(row=2, column=0, padx=5, pady=5, sticky="w")
        
        ttk.Label(gif_ops_frame, text="Crossfade Steps:", style="TLabel").grid(row=2, column=1, padx=5, pady=5, sticky="w")
        self.crossfade_steps_var = tk.StringVar(value="5")
        self.crossfade_steps_entry = ttk.Entry(gif_ops_frame, textvariable=self.crossfade_steps_var, width=5, style="TEntry", validate="key", validatecommand=(self.root.register(self.validate_numeric_min_1), '%P'))
        self.crossfade_steps_entry.grid(row=2, column=2, padx=5, pady=5, sticky="w")
        self.crossfade_steps_var.trace_add("write", lambda *args: self.update_gif_info())
        
        self.loop_crossfade_var = tk.BooleanVar(value=False)
        self.loop_crossfade_check = ttk.Checkbutton(gif_ops_frame, text="Loop Crossfade (Last to First)", variable=self.loop_crossfade_var, style="TCheckbutton", command=self.on_loop_crossfade_toggle)
        self.loop_crossfade_check.grid(row=3, column=0, columnspan=3, padx=5, pady=5, sticky="w")
        self.loop_crossfade_check.config(state=tk.DISABLED if not self.crossfade_var.get() else tk.NORMAL)

        gif_ops_frame.columnconfigure(1, weight=1)

        gif_info_frame = ttk.LabelFrame(right_pane, text="Estimated GIF Info", style="TLabelframe")
        gif_info_frame.pack(padx=5, pady=5, fill="x")
        self.total_frames_label = ttk.Label(gif_info_frame, text="Est. GIF Frames: 0", style="TLabel")
        self.total_frames_label.pack(anchor="w", padx=5)
        self.gif_length_label = ttk.Label(gif_info_frame, text="Est. Duration: 0.0s", style="TLabel")
        self.gif_length_label.pack(anchor="w", padx=5)

        self.create_gif_button = ttk.Button(right_pane, text="Create GIF", command=self.create_gif_wrapper, style="TButton")
        self.create_gif_button.pack(pady=10, fill="x", padx=5)

        gif_player_frame = ttk.LabelFrame(right_pane, text="GIF Preview", style="TLabelframe")
        gif_player_frame.pack(padx=5, pady=5, fill="both", expand=True)
        self.gif_player_label = ttk.Label(gif_player_frame, text="GIF will appear here after creation", anchor=tk.CENTER, background=ENTRY_BG_COLOR, style="TLabel")
        self.gif_player_label.pack(padx=10, pady=10, fill="both", expand=True)

        self.status_var = tk.StringVar(value="Ready.")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, style="TLabel", background=ACCENT_COLOR, foreground=FG_COLOR)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.update_global_effects_listbox()

    def validate_numeric(self, P): return P == "" or (P.isdigit() and int(P) > 0)
    def validate_numeric_min_1(self, P): return P == "" or (P.isdigit() and int(P) >= 1)
    
    def on_crossfade_toggle(self):
        self.update_gif_info()
        if self.crossfade_var.get():
            self.loop_crossfade_check.config(state=tk.NORMAL)
        else:
            self.loop_crossfade_check.config(state=tk.DISABLED)
            self.loop_crossfade_var.set(False) 
        self.update_ui_states()

    def on_loop_crossfade_toggle(self):
        self.update_gif_info()

    def on_listbox_select(self, event=None): self.display_selected_thumbnail(); self.update_ui_states()
    def on_global_effect_select(self, event=None): self.update_ui_states()

    def update_listbox(self):
        self.listbox.delete(0, tk.END)
        for i, frame_path in enumerate(self.frames_list):
            self.listbox.insert(tk.END, f"{i+1}. {os.path.basename(frame_path)}")
        self.update_gif_info()
        self.update_ui_states()
        if not self.frames_list and not self.using_generated_frames: self.clear_thumbnail_and_effects()

    def update_listbox_from_generated_frames(self):
        self.listbox.delete(0, tk.END)
        if self.using_generated_frames:
            for i, _ in enumerate(self.generated_pil_frames):
                self.listbox.insert(tk.END, f"{i+1}. Generated Frame")
        self.update_gif_info()
        self.update_ui_states()
        if self.generated_pil_frames:
            self.listbox.selection_set(0)
            self.listbox.event_generate("<<ListboxSelect>>")
        else:
            self.clear_thumbnail_and_effects()

    def load_frames(self):
        filepaths = filedialog.askopenfilenames(title="Select Frames", filetypes=(("Image files", "*.jpg *.jpeg *.png *.bmp *.gif"), ("All files", "*.*")), parent=self.root)
        if filepaths:
            self.using_generated_frames = False
            self.generated_pil_frames.clear()
            self.frames_list.clear() 
            newly_added_count = 0
            for fp in filepaths:
                if fp not in self.frames_list: self.frames_list.append(fp); newly_added_count += 1
            if newly_added_count > 0:
                self.update_listbox()
                self.listbox.selection_set(0) 
                self.listbox.event_generate("<<ListboxSelect>>")
                self.status_var.set(f"Loaded {newly_added_count} frames. Total: {len(self.frames_list)}.")
            else: self.status_var.set("No new unique frames selected.")
            self.update_ui_states()

    def open_generate_frames_dialog(self):
        generative_effects = {k: v for k, v in self.available_effects.items() if v.get("generative")}
        if not generative_effects: messagebox.showinfo("No Generative Effects", "No generative effects found.", parent=self.root); return

        dialog = tk.Toplevel(self.root); dialog.title("Generate Frames"); dialog.configure(bg=BG_COLOR); dialog.transient(self.root); dialog.grab_set()
        ttk.Label(dialog, text="Select Generative Effect:", style="TLabel").pack(pady=(10,0))
        effect_names = [generative_effects[key]['name'] for key in sorted(generative_effects.keys())]
        self.selected_gen_effect_key_in_dialog = tk.StringVar()
        if effect_names: self.selected_gen_effect_key_in_dialog.set(effect_names[0])
        effect_dropdown = ttk.Combobox(dialog, textvariable=self.selected_gen_effect_key_in_dialog, values=effect_names, state="readonly", width=35, style="TCombobox")
        effect_dropdown.pack(pady=5)
        params_frame_outer = ttk.Frame(dialog, style="TFrame"); params_frame_outer.pack(pady=5, padx=10, fill="both", expand=True)
        canvas = tk.Canvas(params_frame_outer, bg=BG_COLOR, highlightthickness=0)
        scrollbar = ttk.Scrollbar(params_frame_outer, orient="vertical", command=canvas.yview, style="Vertical.TScrollbar")
        self.params_frame_for_generator = ttk.Frame(canvas, style="TFrame", padding=10)
        self.params_frame_for_generator.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.params_frame_for_generator, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set); canvas.pack(side="left", fill="both", expand=True); scrollbar.pack(side="right", fill="y")
        self.effect_param_widgets.clear()

        def _populate_params(*args):
            for widget in self.params_frame_for_generator.winfo_children(): widget.destroy()
            self.effect_param_widgets.clear()
            chosen_name = self.selected_gen_effect_key_in_dialog.get(); effect_key_to_use = None
            for k, ed in generative_effects.items():
                if ed['name'] == chosen_name: effect_key_to_use = k; break
            if effect_key_to_use:
                effect_def = generative_effects[effect_key_to_use]
                if effect_def.get("parameters"):
                    for i, p_info in enumerate(effect_def["parameters"]):
                        ttk.Label(self.params_frame_for_generator, text=p_info.get("label", p_info["name"]) + ":", style="TLabel").grid(row=i, column=0, sticky="w", pady=3, padx=5)
                        val = p_info["default"]; var = None
                        if p_info["type"] == "float":
                            var = tk.DoubleVar(value=float(val))
                            s = ttk.Scale(self.params_frame_for_generator, from_=p_info["min"], to=p_info["max"], variable=var, orient=tk.HORIZONTAL)
                            s.grid(row=i, column=1, sticky="ew", pady=3, padx=5)
                            lbl = ttk.Label(self.params_frame_for_generator, width=5, style="TLabel"); lbl.grid(row=i, column=2, padx=2)
                            var.trace_add("write", lambda n,x,m, sv=var, l=lbl: l.config(text=f"{sv.get():.2f}")); lbl.config(text=f"{var.get():.2f}")
                            self.effect_param_widgets[p_info["name"]] = (var, "float", s, lbl)
                        elif p_info["type"] == "int":
                            var = tk.IntVar(value=int(val))
                            s = ttk.Scale(self.params_frame_for_generator, from_=p_info["min"], to=p_info["max"], variable=var, orient=tk.HORIZONTAL)
                            s.grid(row=i, column=1, sticky="ew", pady=3, padx=5)
                            lbl = ttk.Label(self.params_frame_for_generator, width=5, style="TLabel"); lbl.grid(row=i, column=2, padx=2)
                            var.trace_add("write", lambda n,x,m, sv=var, l=lbl: l.config(text=f"{sv.get()}")); lbl.config(text=f"{var.get()}")
                            self.effect_param_widgets[p_info["name"]] = (var, "int", s, lbl)
                        elif p_info["type"] == "string_options":
                            var = tk.StringVar(value=str(val))
                            cb = ttk.Combobox(self.params_frame_for_generator, textvariable=var, values=p_info["options"], state="readonly", style="TCombobox")
                            cb.grid(row=i, column=1, sticky="ew", pady=3, padx=5)
                            self.effect_param_widgets[p_info["name"]] = (var, "string_options", cb)
                        self.params_frame_for_generator.columnconfigure(1, weight=1)
            dialog.update_idletasks(); canvas.config(scrollregion=canvas.bbox("all"))
        self.selected_gen_effect_key_in_dialog.trace_add("write", _populate_params); _populate_params()
        btn_frame = ttk.Frame(dialog, style="TFrame"); btn_frame.pack(pady=10, side="bottom")
        ttk.Button(btn_frame, text="Generate & Use", command=lambda d=dialog, ge=generative_effects: self.execute_frame_generation(d, ge), style="TButton").pack(side="left", padx=10)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy, style="TButton").pack(side="left", padx=10)
        dialog.update_idletasks(); dialog_w = 450; dialog_h = max(350, params_frame_outer.winfo_reqheight() + 150); dialog.geometry(f"{dialog_w}x{min(dialog_h, 600)}")


    def execute_frame_generation(self, dialog, generative_effects_map):
        chosen_name = self.selected_gen_effect_key_in_dialog.get(); effect_key_to_run = None
        for k, ed in generative_effects_map.items():
            if ed['name'] == chosen_name: effect_key_to_run = k; break
        if not effect_key_to_run: dialog.destroy(); return
        effect_def = generative_effects_map[effect_key_to_run]; params_to_pass = {}
        if "parameters" in effect_def:
            for p_info in effect_def["parameters"]:
                name = p_info["name"]; widget_info = self.effect_param_widgets.get(name)
                if widget_info: params_to_pass[name] = widget_info[0].get()
        try:
            self.status_var.set(f"Generating frames with '{effect_def['name']}'..."); self.root.update_idletasks()
            module = importlib.import_module(effect_def["module"]); func = getattr(module, effect_def["function"])
            generated_frames = func(**params_to_pass)
            if generated_frames and isinstance(generated_frames, list) and all(isinstance(f, Image.Image) for f in generated_frames):
                self.frames_list.clear(); self.generated_pil_frames = generated_frames; self.using_generated_frames = True
                self.update_listbox_from_generated_frames()
                self.status_var.set(f"Generated {len(generated_frames)} frames. Now using them.")
            else: messagebox.showerror("Generation Error", "Effect did not return valid list of PIL Images.", parent=self.root); self.status_var.set("Frame generation failed.")
        except Exception as e: messagebox.showerror("Generation Error", f"Error during frame generation: {e}", parent=self.root); self.status_var.set(f"Generation error: {e}")
        finally: dialog.destroy()


    def clear_all(self):
        if not self.frames_list and not self.global_effects_stack and not self.generated_pil_frames: return
        if messagebox.askyesno("Confirm Clear", "Clear all loaded/generated frames and effects stack?", parent=self.root):
            self.frames_list.clear(); self.generated_pil_frames.clear(); self.using_generated_frames = False
            self.global_effects_stack.clear()
            self.update_listbox_from_generated_frames() 
            self.update_global_effects_listbox()
            self.clear_thumbnail_and_effects()
            self.stop_gif_animation(clear_label=True)
            self.animation_type_var.set("None")
            self.status_var.set("All cleared."); self.update_gif_info()

    def move_up(self):
        target_list = self.generated_pil_frames if self.using_generated_frames else self.frames_list
        sel = self.listbox.curselection(); idx = sel[0] if sel else -1
        if idx > 0 and idx < len(target_list):
            target_list[idx], target_list[idx-1] = target_list[idx-1], target_list[idx]
            if self.using_generated_frames: self.update_listbox_from_generated_frames()
            else: self.update_listbox()
            self.listbox.selection_set(idx-1); self.listbox.activate(idx-1)
            self.listbox.event_generate("<<ListboxSelect>>")

    def move_down(self):
        target_list = self.generated_pil_frames if self.using_generated_frames else self.frames_list
        sel = self.listbox.curselection(); idx = sel[0] if sel else -1
        if idx != -1 and idx < len(target_list) - 1:
            target_list[idx], target_list[idx+1] = target_list[idx+1], target_list[idx]
            if self.using_generated_frames: self.update_listbox_from_generated_frames()
            else: self.update_listbox()
            self.listbox.selection_set(idx+1); self.listbox.activate(idx+1)
            self.listbox.event_generate("<<ListboxSelect>>")

    def remove_selected(self):
        sel = self.listbox.curselection(); idx = sel[0] if sel else -1
        if idx != -1:
            target_list_was_generated = self.using_generated_frames
            target_list = self.generated_pil_frames if self.using_generated_frames else self.frames_list
            if 0 <= idx < len(target_list): del target_list[idx]
            
            if target_list_was_generated:
                self.update_listbox_from_generated_frames()
                if not self.generated_pil_frames: self.using_generated_frames = False 
            else: self.update_listbox()

            if target_list: 
                new_sel_idx = min(idx, len(target_list)-1)
                if new_sel_idx >= 0: self.listbox.selection_set(new_sel_idx); self.listbox.activate(new_sel_idx)
                self.listbox.event_generate("<<ListboxSelect>>")
            else: 
                self.clear_thumbnail_and_effects(); self.update_ui_states()
            self.status_var.set("Frame removed.")

    def display_selected_thumbnail(self, event=None):
        sel = self.listbox.curselection(); idx = sel[0] if sel else -1
        if idx == -1: self.clear_thumbnail_and_effects(); return
        try:
            if self.using_generated_frames:
                if 0 <= idx < len(self.generated_pil_frames): self.original_thumbnail_pil = self.generated_pil_frames[idx].copy().convert("RGBA")
                else: self.clear_thumbnail_and_effects(); return
            else: 
                if 0 <= idx < len(self.frames_list): self.original_thumbnail_pil = Image.open(self.frames_list[idx]).convert("RGBA")
                else: self.clear_thumbnail_and_effects(); return
            self.apply_thumbnail_effects()
        except Exception as e: self.clear_thumbnail_and_effects(); self.status_var.set(f"Preview error: {e}")


    def apply_thumbnail_effects(self):
        if not self.original_thumbnail_pil:
            sel = self.listbox.curselection()
            if sel and not self.original_thumbnail_pil: self.display_selected_thumbnail()
            else: self.clear_thumbnail_and_effects()
            return
        processed_img = self._apply_effects_to_image(self.original_thumbnail_pil)
        try:
            processed_img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
            self.current_thumbnail_photo = ImageTk.PhotoImage(processed_img)
            self.thumbnail_label.configure(image=self.current_thumbnail_photo, text="")
            self.thumbnail_label.image = self.current_thumbnail_photo
        except Exception as e: self.clear_thumbnail_and_effects(False); self.status_var.set(f"Thumb effect error: {e}")

    def clear_thumbnail_and_effects(self, clear_original=True):
        _empty_img_ref = ImageTk.PhotoImage(Image.new('RGBA', THUMBNAIL_SIZE, (0,0,0,0))) 
        self.thumbnail_label.configure(image=_empty_img_ref, text=""); self.thumbnail_label.image = _empty_img_ref
        self.current_thumbnail_photo = None
        if clear_original: self.original_thumbnail_pil = None
        if self.original_thumbnail_pil and not clear_original:
             try:
                temp_thumb = self.original_thumbnail_pil.copy(); temp_thumb.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
                self.current_thumbnail_photo = ImageTk.PhotoImage(temp_thumb)
                self.thumbnail_label.configure(image=self.current_thumbnail_photo, text=""); self.thumbnail_label.image = self.current_thumbnail_photo
             except Exception as e:
                print(f"Error: could not redraw the original thumbnail, preview left blank: {e}", file=sys.stderr)
                self.status_var.set(f"Thumbnail preview failed: {e}")

    def browse_output(self):
        filename = filedialog.asksaveasfilename(defaultextension=".gif", filetypes=(("GIF files", "*.gif"), ("All files", "*.*")), initialfile=self.output_name_entry.get() or "animation.gif", parent=self.root)
        if filename: self.output_name_entry.delete(0, tk.END); self.output_name_entry.insert(0, filename)

    def _generate_crossfade_frames(self, img1, img2, steps):
        faded = []
        for i in range(1, int(steps) + 1):
            alpha = i / (int(steps) + 1.0)
            faded.append(Image.blend(img1, img2, alpha))
        return faded

    def update_gif_info(self):
        num_base = len(self.generated_pil_frames) if self.using_generated_frames else len(self.frames_list)
        total_f = num_base
        anim_type = self.animation_type_var.get()
        if anim_type == "Ping-Pong" and num_base > 1: total_f = num_base * 2 - 2
        try: fps = int(self.fps_var.get()); assert fps > 0
        except: fps = 1
        
        if self.crossfade_var.get() and total_f > 0:
            try: cf_steps = int(self.crossfade_steps_var.get()); assert cf_steps >= 1
            except: cf_steps = 1
            num_transitions = total_f -1 if total_f > 1 else 0
            if self.loop_crossfade_var.get() and total_f > 0: 
                num_transitions += 1
            total_f += num_transitions * cf_steps
        
        duration_s = total_f / fps if fps > 0 and total_f > 0 else 0.0
        self.total_frames_label.config(text=f"Est. GIF Frames: {total_f}")
        self.gif_length_label.config(text=f"Est. Duration: {duration_s:.2f}s")

    def set_processing_state(self, processing):
        state = tk.DISABLED if processing else tk.NORMAL
        widgets_to_toggle = [self.load_button, self.generate_frames_button, self.clear_button, 
                             self.listbox, self.up_button, self.down_button, self.remove_button, 
                             self.output_name_entry, self.fps_entry, self.crossfade_check,
                             self.crossfade_steps_entry, self.create_gif_button, self.add_effect_button,
                             self.remove_effect_button, self.configure_effect_button, self.global_effects_listbox,
                             self.animation_dropdown, self.loop_crossfade_check]
        for widget in widgets_to_toggle:
            try: widget.config(state=state)
            except tk.TclError: pass 
        if not processing: self.update_ui_states()

    def create_gif_wrapper(self):
        current_frame_count = len(self.generated_pil_frames) if self.using_generated_frames else len(self.frames_list)
        if not current_frame_count: messagebox.showerror("Error", "No frames loaded or generated.", parent=self.root); return
        self.set_processing_state(True)
        self.status_var.set("Processing... Please wait.")
        self.root.update_idletasks()
        try: self._create_gif_logic()
        finally: self.set_processing_state(False)

    def open_add_effect_dialog(self):
        non_gen_effects = {k:v for k,v in self.available_effects.items() if not v.get("generative")}
        if not non_gen_effects: messagebox.showinfo("No Effects", "No (non-generative) effects found.", parent=self.root); return
        dialog = tk.Toplevel(self.root); dialog.title("Add Effect"); dialog.geometry("350x250"); dialog.configure(bg=BG_COLOR); dialog.transient(self.root); dialog.grab_set()
        ttk.Label(dialog, text="Select Effect:", style="TLabel").pack(pady=(10,0))
        effect_names = [non_gen_effects[key]['name'] for key in sorted(non_gen_effects.keys())]
        self.selected_effect_key_in_dialog = tk.StringVar()
        if effect_names: self.selected_effect_key_in_dialog.set(effect_names[0])
        effect_dropdown = ttk.Combobox(dialog, textvariable=self.selected_effect_key_in_dialog, values=effect_names, state="readonly", width=30, style="TCombobox")
        effect_dropdown.pack(pady=5)
        desc_label = ttk.Label(dialog, text="", style="TLabel", wraplength=300); desc_label.pack(pady=5, fill="x", padx=10)
        def _update_desc(*args):
            name = self.selected_effect_key_in_dialog.get()
            for k, ed in non_gen_effects.items(): 
                if ed['name'] == name: desc_label.config(text=ed.get('description','')); break
        self.selected_effect_key_in_dialog.trace_add("write", _update_desc); _update_desc()
        btn_frame = ttk.Frame(dialog, style="TFrame"); btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Add", command=lambda d=dialog: self.add_selected_effect_from_dialog(d), style="TButton").pack(side="left", padx=10)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy, style="TButton").pack(side="left", padx=10)

    def add_selected_effect_from_dialog(self, dialog):
        chosen_name = self.selected_effect_key_in_dialog.get(); effect_key_to_add = None
        non_gen_effects = {k:v for k,v in self.available_effects.items() if not v.get("generative")}
        for k, ed in non_gen_effects.items():
            if ed['name'] == chosen_name: effect_key_to_add = k; break
        if effect_key_to_add:
            ed_def = self.available_effects[effect_key_to_add]; params = {}
            if "parameters" in ed_def:
                for p_info in ed_def["parameters"]: params[p_info["name"]] = p_info["default"]
            self.global_effects_stack.append({'id': os.urandom(4).hex(), 'effect_key': effect_key_to_add, 'params': params})
            self.update_global_effects_listbox()
            if "parameters" in ed_def and ed_def["parameters"]:
                self.global_effects_listbox.selection_clear(0, tk.END)
                self.global_effects_listbox.selection_set(len(self.global_effects_stack) - 1)
                self.configure_selected_global_effect()
        dialog.destroy()

    def update_global_effects_listbox(self):
        self.global_effects_listbox.delete(0, tk.END)
        for i, effect_instance in enumerate(self.global_effects_stack):
            effect_def = self.available_effects[effect_instance['effect_key']]
            param_summary = ", ".join([f"{k}={v}" for k,v in effect_instance['params'].items()])
            display_text = f"{i+1}. {effect_def['name']}" + (f" ({param_summary})" if param_summary else "")
            self.global_effects_listbox.insert(tk.END, display_text)
        self.apply_thumbnail_effects() 
        self.update_ui_states()

    def remove_selected_global_effect(self):
        sel = self.global_effects_listbox.curselection(); idx = sel[0] if sel else -1
        if idx != -1: del self.global_effects_stack[idx]; self.update_global_effects_listbox()

    def configure_selected_global_effect(self):
        sel = self.global_effects_listbox.curselection(); stack_idx = sel[0] if sel else -1
        if stack_idx == -1: return
        effect_instance = self.global_effects_stack[stack_idx]
        effect_def = self.available_effects[effect_instance['effect_key']]
        if not effect_def.get("parameters"): messagebox.showinfo("No Config", f"Effect '{effect_def['name']}' has no parameters.", parent=self.root); return

        dialog = tk.Toplevel(self.root); dialog.title(f"Configure: {effect_def['name']}"); dialog.configure(bg=BG_COLOR); dialog.transient(self.root); dialog.grab_set()
        self.effect_param_widgets.clear()
        param_frame_outer = ttk.Frame(dialog, style="TFrame"); param_frame_outer.pack(pady=5, padx=10, fill="both", expand=True)
        canvas = tk.Canvas(param_frame_outer, bg=BG_COLOR, highlightthickness=0)
        scrollbar = ttk.Scrollbar(param_frame_outer, orient="vertical", command=canvas.yview, style="Vertical.TScrollbar")
        param_frame = ttk.Frame(canvas, style="TFrame", padding=10)
        param_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=param_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set); canvas.pack(side="left", fill="both", expand=True); scrollbar.pack(side="right", fill="y")

        for i, p_info in enumerate(effect_def["parameters"]):
            ttk.Label(param_frame, text=p_info.get("label", p_info["name"]) + ":", style="TLabel").grid(row=i, column=0, sticky="w", pady=3, padx=5)
            curr_val = effect_instance['params'].get(p_info["name"], p_info["default"])
            var = None
            if p_info["type"] == "float":
                var = tk.DoubleVar(value=float(curr_val))
                s = ttk.Scale(param_frame, from_=p_info["min"], to=p_info["max"], variable=var, orient=tk.HORIZONTAL)
                s.grid(row=i, column=1, sticky="ew", pady=3, padx=5)
                lbl = ttk.Label(param_frame, width=5, style="TLabel"); lbl.grid(row=i, column=2, padx=2)
                var.trace_add("write", lambda n,x,m, sv=var, l=lbl: l.config(text=f"{sv.get():.2f}")); lbl.config(text=f"{var.get():.2f}")
                self.effect_param_widgets[p_info["name"]] = (var, "float", s, lbl)
            elif p_info["type"] == "int":
                var = tk.IntVar(value=int(curr_val))
                s = ttk.Scale(param_frame, from_=p_info["min"], to=p_info["max"], variable=var, orient=tk.HORIZONTAL)
                s.grid(row=i, column=1, sticky="ew", pady=3, padx=5)
                lbl = ttk.Label(param_frame, width=5, style="TLabel"); lbl.grid(row=i, column=2, padx=2)
                var.trace_add("write", lambda n,x,m, sv=var, l=lbl: l.config(text=f"{sv.get()}")); lbl.config(text=f"{var.get()}")
                self.effect_param_widgets[p_info["name"]] = (var, "int", s, lbl)
            elif p_info["type"] == "boolean":
                var = tk.BooleanVar(value=bool(curr_val))
                ttk.Checkbutton(param_frame, variable=var, style="TCheckbutton").grid(row=i, column=1, sticky="w", pady=3, padx=5)
                self.effect_param_widgets[p_info["name"]] = (var, "boolean")
            elif p_info["type"] == "string_options":
                var = tk.StringVar(value=str(curr_val))
                cb = ttk.Combobox(param_frame, textvariable=var, values=p_info["options"], state="readonly", style="TCombobox")
                cb.grid(row=i, column=1, sticky="ew", pady=3, padx=5)
                self.effect_param_widgets[p_info["name"]] = (var, "string_options", cb)
            param_frame.columnconfigure(1, weight=1)
        
        btn_frame = ttk.Frame(dialog, style="TFrame"); btn_frame.pack(pady=10, side="bottom")
        ttk.Button(btn_frame, text="Apply", command=lambda s_idx=stack_idx, d=dialog: self.save_configured_effect_params(s_idx, d), style="TButton").pack(side="left", padx=10)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy, style="TButton").pack(side="left", padx=10)
        dialog.update_idletasks(); dialog_w = 450; dialog_h = max(300, param_frame_outer.winfo_reqheight() + 120); dialog.geometry(f"{dialog_w}x{min(dialog_h, 550)}")
        canvas.config(scrollregion=canvas.bbox("all"))


    def save_configured_effect_params(self, stack_idx, dialog):
        new_params = {}
        effect_def = self.available_effects[self.global_effects_stack[stack_idx]['effect_key']]
        for p_info in effect_def["parameters"]:
            name = p_info["name"]; widget_info = self.effect_param_widgets.get(name)
            if widget_info:
                var, p_type = widget_info[0], widget_info[1]
                if p_type == "float": new_params[name] = round(var.get(), 2)
                else: new_params[name] = var.get()
        self.global_effects_stack[stack_idx]['params'] = new_params
        self.update_global_effects_listbox(); dialog.destroy()

    def _apply_effects_to_image(self, image_pil):
        processed_image = image_pil.copy()
        for effect_instance in self.global_effects_stack:
            effect_key = effect_instance['effect_key']; params = effect_instance['params']
            effect_def = self.available_effects[effect_key]
            try:
                module = importlib.import_module(effect_def["module"])
                func = getattr(module, effect_def["function"])
                processed_image = func(processed_image, **params)
            except Exception as e: print(f"Error applying '{effect_def['name']}': {e}")
        return processed_image

    def _get_base_frames_for_gif(self):
        if self.using_generated_frames:
            if not self.generated_pil_frames: messagebox.showerror("Error", "No generated frames.", parent=self.root); return []
            if len(self.generated_pil_frames) > 0:
                target_size = self.generated_pil_frames[0].size
                return [f.resize(target_size, Image.Resampling.LANCZOS) if f.size != target_size else f for f in self.generated_pil_frames]
            return []
        else: 
            loaded_frames = []; target_size = None
            if not self.frames_list: return loaded_frames
            try:
                first_raw_img = Image.open(self.frames_list[0]).convert("RGBA"); target_size = first_raw_img.size
            except Exception as e: messagebox.showerror("Error", f"First frame load error: {e}", parent=self.root); return []
            for i, fp in enumerate(self.frames_list):
                self.status_var.set(f"Loading base {i+1}/{len(self.frames_list)}..."); self.root.update_idletasks()
                try:
                    img = Image.open(fp).convert("RGBA")
                    if img.size != target_size: img = img.resize(target_size, Image.Resampling.LANCZOS)
                    loaded_frames.append(img)
                except Exception as e: print(f"Skipping {fp}: {e}")
            return loaded_frames

    def _apply_animation_to_frames(self, pil_frames):
        anim_type = self.animation_type_var.get()
        if anim_type == "Reverse": return pil_frames[::-1]
        if anim_type == "Ping-Pong" and len(pil_frames) > 1: return pil_frames + pil_frames[-2:0:-1]
        return pil_frames

    def _create_gif_logic(self):
        out_fn = self.output_name_entry.get(); fps_val = self.fps_var.get(); cf_steps_val = self.crossfade_steps_var.get()
        if not out_fn: messagebox.showerror("Error", "Output filename needed.", parent=self.root); self.status_var.set("Cancelled."); return
        try: fps = int(fps_val); assert fps > 0
        except: messagebox.showerror("Error", "Invalid FPS.", parent=self.root); self.status_var.set("Cancelled."); return
        
        do_cf = self.crossfade_var.get(); cf_steps = 0
        if do_cf:
            try: cf_steps = int(cf_steps_val); assert cf_steps >= 1
            except: messagebox.showerror("Error", "Invalid Crossfade Steps.", parent=self.root); self.status_var.set("Cancelled."); return
        
        do_loop_crossfade = self.loop_crossfade_var.get() and do_cf

        base_frames = self._get_base_frames_for_gif()
        if not base_frames: self.status_var.set("GIF failed: No base frames."); return
        animated_frames = self._apply_animation_to_frames(base_frames)
        if not animated_frames: self.status_var.set("GIF failed: Animation error."); return
        
        processed_effect_frames = []; target_size_after_effects = None
        for i, img in enumerate(animated_frames):
            self.status_var.set(f"Effects on frame {i+1}/{len(animated_frames)}..."); self.root.update_idletasks()
            effected_img = self._apply_effects_to_image(img)
            if i == 0: target_size_after_effects = effected_img.size
            elif effected_img.size != target_size_after_effects:
                effected_img = effected_img.resize(target_size_after_effects, Image.Resampling.LANCZOS)
            processed_effect_frames.append(effected_img)
        if not processed_effect_frames: self.status_var.set("GIF failed: Effects error."); return

        final_gif_frames = []
        if processed_effect_frames:
            first_frame_of_sequence_for_loop = processed_effect_frames[0]
            for i, current_img in enumerate(processed_effect_frames):
                final_gif_frames.append(current_img)
                if do_cf and i < len(processed_effect_frames) - 1:
                    self.status_var.set(f"Crossfading {i+1}-{i+2}..."); self.root.update_idletasks()
                    next_img = processed_effect_frames[i+1]
                    if current_img.size != next_img.size: next_img = next_img.resize(current_img.size, Image.Resampling.LANCZOS)
                    final_gif_frames.extend(self._generate_crossfade_frames(current_img, next_img, cf_steps))
            
            if do_loop_crossfade and len(processed_effect_frames) > 0:
                last_frame_of_sequence = processed_effect_frames[-1]
                self.status_var.set(f"Loop crossfading Last to First..."); self.root.update_idletasks()
                first_frame_target = first_frame_of_sequence_for_loop.resize(last_frame_of_sequence.size, Image.Resampling.LANCZOS) if last_frame_of_sequence.size != first_frame_of_sequence_for_loop.size else first_frame_of_sequence_for_loop
                final_gif_frames.extend(self._generate_crossfade_frames(last_frame_of_sequence, first_frame_target, cf_steps))

        self.pil_images_for_gif_processing = final_gif_frames
        if not self.pil_images_for_gif_processing: messagebox.showerror("Error", "No frames to save after all processing.", parent=self.root); self.status_var.set("GIF failed."); return
        
        self.gif_animation_delay = int(1000 / fps)
        try:
            self.status_var.set(f"Saving GIF to {out_fn}..."); self.root.update_idletasks()
            self.pil_images_for_gif_processing[0].save(out_fn, save_all=True, append_images=self.pil_images_for_gif_processing[1:], duration=self.gif_animation_delay, loop=0, disposal=2, optimize=False)
            messagebox.showinfo("Success", f"GIF saved as {out_fn}", parent=self.root); self.status_var.set(f"GIF saved: {out_fn}")
            self.load_and_play_gif(out_fn)
        except Exception as e: messagebox.showerror("Error Saving GIF", f"Could not save: {e}", parent=self.root); self.status_var.set(f"Error saving: {e}")


    def update_ui_states(self):
        current_frame_count = len(self.generated_pil_frames) if self.using_generated_frames else len(self.frames_list)
        list_empty = current_frame_count == 0
        sel = self.listbox.curselection(); has_sel = bool(sel); idx = sel[0] if has_sel else -1
        
        self.remove_button.config(state=tk.NORMAL if has_sel and not list_empty else tk.DISABLED)
        self.clear_button.config(state=tk.NORMAL if not list_empty or self.global_effects_stack else tk.DISABLED)
        self.up_button.config(state=tk.NORMAL if has_sel and idx > 0 else tk.DISABLED)
        self.down_button.config(state=tk.NORMAL if has_sel and idx < current_frame_count - 1 else tk.DISABLED)
        
        self.create_gif_button.config(state=tk.NORMAL if not list_empty else tk.DISABLED)
        self.animation_dropdown.config(state=tk.NORMAL if not list_empty else tk.DISABLED)
        
        cf_enabled = self.crossfade_var.get()
        self.crossfade_steps_entry.config(state=tk.NORMAL if cf_enabled else tk.DISABLED)
        self.loop_crossfade_check.config(state=tk.NORMAL if cf_enabled else tk.DISABLED)
        if not cf_enabled: self.loop_crossfade_var.set(False)


        glob_sel = self.global_effects_listbox.curselection(); has_glob_sel = bool(glob_sel)
        self.remove_effect_button.config(state=tk.NORMAL if has_glob_sel else tk.DISABLED)
        can_config = False
        if has_glob_sel:
            stack_idx = glob_sel[0]
            if stack_idx < len(self.global_effects_stack):
                effect_key = self.global_effects_stack[stack_idx]['effect_key']
                if effect_key in self.available_effects and self.available_effects[effect_key].get("parameters"):
                    can_config = True
        self.configure_effect_button.config(state=tk.NORMAL if can_config else tk.DISABLED)
        
        generative_effects_exist = any(v.get("generative") for v in self.available_effects.values())
        self.generate_frames_button.config(state=tk.NORMAL if generative_effects_exist else tk.DISABLED)
        non_gen_effects_exist = any(not v.get("generative") for v in self.available_effects.values())
        self.add_effect_button.config(state=tk.NORMAL if non_gen_effects_exist else tk.DISABLED)


    def stop_gif_animation(self, clear_label=False):
        if self.gif_player_after_id: self.root.after_cancel(self.gif_player_after_id); self.gif_player_after_id = None
        self.gif_player_frames.clear(); self.gif_player_current_frame_index = 0
        if clear_label: self.gif_player_label.configure(image='', text="GIF will appear here"); self.gif_player_label.image = None

    def load_and_play_gif(self, filepath):
        self.stop_gif_animation(clear_label=True)
        try:
            gif_image = Image.open(filepath); player_w = self.gif_player_label.winfo_width(); max_h = GIF_PREVIEW_MAX_WIDTH * 1.5 
            if player_w <= 1: player_w = GIF_PREVIEW_MAX_WIDTH 
            
            temp_frames = [] 
            for i in range(gif_image.n_frames):
                gif_image.seek(i); frame = gif_image.copy().convert("RGBA")
                img_w, img_h = frame.size; current_player_w = min(player_w, GIF_PREVIEW_MAX_WIDTH) 
                
                final_w, final_h = img_w, img_h
                if img_w > current_player_w: 
                    ratio = current_player_w / img_w
                    final_w = current_player_w
                    final_h = int(img_h * ratio)
                if final_h > max_h: 
                    ratio = max_h / final_h
                    final_h = max_h
                    final_w = int(final_w * ratio)
                
                if (final_w, final_h) != (img_w, img_h): 
                    frame = frame.resize((final_w, final_h), Image.Resampling.LANCZOS)
                
                temp_frames.append(ImageTk.PhotoImage(frame))
            
            self.gif_player_frames = temp_frames 

            if self.gif_player_frames:
                try: self.gif_animation_delay = gif_image.info['duration']
                except KeyError: self.gif_animation_delay = int(1000 / (int(self.fps_var.get()) if self.fps_var.get().isdigit() and int(self.fps_var.get()) > 0 else 10) )
                if self.gif_animation_delay <= 10: self.gif_animation_delay = 100
                self.gif_player_current_frame_index = 0; self.animate_gif(); self.status_var.set(f"Playing: {os.path.basename(filepath)}")
            else: self.gif_player_label.configure(image='', text="Could not load GIF frames for preview.")
        except FileNotFoundError: messagebox.showerror("Error", f"GIF not found: {filepath}", parent=self.root); self.status_var.set("GIF preview failed.")
        except Exception as e: messagebox.showerror("Error Playing GIF", f"Could not play: {e}", parent=self.root); self.gif_player_label.configure(image='', text="Error playing GIF."); self.status_var.set(f"GIF preview error: {e}")


    def animate_gif(self):
        if not self.gif_player_frames or self.gif_player_current_frame_index >= len(self.gif_player_frames): return
        frame_img = self.gif_player_frames[self.gif_player_current_frame_index]
        self.gif_player_label.configure(image=frame_img, text=""); self.gif_player_label.image = frame_img
        self.gif_player_current_frame_index = (self.gif_player_current_frame_index + 1) % len(self.gif_player_frames)
        self.gif_player_after_id = self.root.after(self.gif_animation_delay, self.animate_gif)

if __name__ == "__main__":
    root = tk.Tk()
    app = FrameAssemblerApp(root)
    root.mainloop()