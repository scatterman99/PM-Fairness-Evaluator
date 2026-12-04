from io import BytesIO

from framework import *

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog

from PIL import Image, ImageTk

import threading


class GUI:
    def __init__(self, window:tk.Tk):
        self.data = Data()

        self._thread = None
        self._result = {}
        self.loading = None

        self.compute_window = None

        self.bool_attr_checks = {}
        self.num_attr_checks = {}

        self.bool_attr_rb = {}
        self.num_attr_rb = {}
        self.bool_attr_tf = {}
        self.num_attr_lm = {}

        self.thr_slider = None
        self.noise_thr = None
        self.thr_label = None

        self.auto_eval_var = None
        self.only_auto_eval_var = None
        self.only_auto_eval_chk = None

        self.p_val_var = None
        self.p_val_slider = None
        self.p_val_label = None

        self.min_entry = None
        self.max_entry = None

        self.entropia_var = None
        self.entropia_chk = None

        self._comp_result = ""

        self.img_t_photo = {}
        self.img_f_photo = {}

        self.img_b_photo = []
        self.img_u_photo = []

        window.title("PM Fairness Evaluator")
        window.geometry("1024x576")
        window.resizable(False, False)

        self.root = window

        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=1)

        self.root.rowconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=10)
        self.root.rowconfigure(2, weight=1)

        self.top = tk.Frame(self.root)
        self.top.grid(row=0, column=0, columnspan=2, sticky="ew")

        self.left = tk.Frame(self.root)
        self.left.grid(row=1, column=0, sticky="nsew")

        self.right = tk.Frame(self.root)
        self.right.grid(row=1, column=1, sticky="nsew")

        self.bottom = tk.Frame(self.root)
        self.bottom.grid(row=2, column=0, columnspan=2, sticky="ew")

        self.load_button = ttk.Button(self.top, text="Load .xes file", command=self.load_xes)
        self.load_button.pack()

        self.compute_button = None

        self.result_frame = None
        self.window_frame = None

        self.export_frame = None

        self.export_button = None

        self.csv_chk = None
        self.csv_var = None

        self.pnml_chk = None
        self.pnml_var = None

        self.png_chk = None
        self.png_var = None

        self._save_result = None

    def load_xes(self):
        path = filedialog.askopenfilename(
            defaultextension=".xes",
            filetypes=[(".xes file", "*.xes"), (".xes.gz file", "*.xes.gz"), ("All files", "*.*")]
        )
        if not path:
            return

        self.show_loading("Loading .xes file...")

        def worker():
            try:
                self._result["log"] = import_xes(path)
                if self._result["log"] is None:
                    self._result["error"] = "File is not a valid .xes/.xes.gz event log."
            except Exception as e:
                self._result["error"] = e

        self._thread = threading.Thread(target=worker, daemon=True)
        self._thread.start()
        self.root.after(100, self._check_loading)

    def _check_loading(self):
        if self._thread.is_alive():
            self.root.after(100, self._check_loading)
            return

        self.hide_loading()

        if "error" in self._result:
            messagebox.showerror("Error", f"Error loading:\n{self._result['error']}")
            self._result = {}
        else:
            self.data.log = self._result["log"]
            self._result = {}
            self.clear_all()
            self._load_commands_left()
            self._load_commands_right()
            self._load_commands_bottom()

    def show_loading(self, text):
        self.loading = tk.Toplevel(self.root)
        self.loading.title("Please wait...")
        self.loading.resizable(False, False)
        self.loading.transient(self.root)
        self.loading.protocol("WM_DELETE_WINDOW", lambda: None)
        tk.Label(self.loading, text=text, padx=40, pady=25).pack()

        self.loading.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - self.loading.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - self.loading.winfo_height()) // 2
        self.loading.geometry(f"+{x}+{y}")

        self.loading.grab_set()

    def hide_loading(self):
        self.loading.grab_release()
        self.loading.destroy()

    def clear_all(self):
        for widget in self.left.winfo_children():
            widget.destroy()
        for widget in self.right.winfo_children():
            widget.destroy()
        for widget in self.bottom.winfo_children():
            widget.destroy()

        self.bool_attr_checks = {}
        self.num_attr_checks = {}

        self.bool_attr_rb = {}
        self.num_attr_rb = {}
        self.bool_attr_tf = {}
        self.num_attr_lm = {}

        self.thr_slider = None
        self.noise_thr = None
        self.thr_label = None

        self.auto_eval_var = None
        self.only_auto_eval_var = None
        self.only_auto_eval_chk = None

        self.p_val_var = None
        self.p_val_slider = None
        self.p_val_label = None

        self.min_entry = None
        self.max_entry = None

        self.compute_button = None

        self.img_b_photo = []
        self.img_u_photo = []


    def _load_commands_left(self):
        self.left.columnconfigure(0, weight=1)
        self.left.columnconfigure(1, weight=1)
        self.left.columnconfigure(2, weight=1)
        ttk.Label(self.left, text="Boolean Attributes").grid(row=0, column=0, sticky="nw", columnspan=3)

        my_attr_bool = get_attribute_names(self.data.log, get_boolean_attr=True, get_numeric_attr=False)
        self.data.attr_bool = my_attr_bool
        i = 1
        for attr in self.data.attr_bool:
            var = tk.BooleanVar()
            self.bool_attr_checks[attr] = var
            (ttk.Checkbutton(self.left, text=attr, variable=var, command=self.attr_check_con)
             .grid(row=i, column=0, sticky="nw"))

            rb_var = tk.BooleanVar(value=True)
            rb_t = ttk.Radiobutton(self.left, text="True", variable=rb_var, value=True)
            rb_t.grid(row=i, column=1,sticky="nw")
            rb_f = ttk.Radiobutton(self.left, text="False", variable=rb_var, value=False)
            rb_f.grid(row=i, column=2, sticky="nw")
            self.bool_attr_tf[attr] = rb_var
            self.bool_attr_rb[attr] = (rb_t, rb_f)
            self.bool_attr_rb[attr][0].configure(state="disabled")
            self.bool_attr_rb[attr][1].configure(state="disabled")

            i += 1

        print(self.data.attr_bool)
        ttk.Label(self.left, text="Numeric Attributes").grid(row=i, column=0, sticky="nw")
        my_attr_num = get_attribute_names(self.data.log, get_boolean_attr=False, get_numeric_attr=True)
        num_attr = {attr_name: get_median(attribute_key=attr_name, log=self.data.log) for attr_name in my_attr_num}
        self.data.attr_num = num_attr
        i += 1
        for attr, med in self.data.attr_num.items():
            var = tk.BooleanVar()
            self.num_attr_checks[(attr, med)] = var
            (ttk.Checkbutton(self.left, text=f"({attr}, {med})", variable=var, command=self.attr_check_con)
             .grid(row=i, column=0,sticky="nw"))

            rb_var = tk.BooleanVar(value=True)
            rb_l = ttk.Radiobutton(self.left, text="Less than", variable=rb_var, value=True)
            rb_l.grid(row=i, column=1, sticky="nw")
            rb_m = ttk.Radiobutton(self.left, text="More than", variable=rb_var, value=False)
            rb_m.grid(row=i, column=2, sticky="nw")
            self.num_attr_lm[attr] = rb_var
            self.num_attr_rb[attr] = (rb_l, rb_m)
            self.num_attr_rb[attr][0].configure(state="disabled")
            self.num_attr_rb[attr][1].configure(state="disabled")

            i += 1


    def attr_check_con(self):
        for attr, val in self.bool_attr_checks.items():
            if val.get() and not self.auto_eval_var.get():
                self.bool_attr_rb[attr][0].configure(state="normal")
                self.bool_attr_rb[attr][1].configure(state="normal")
            else:
                self.bool_attr_rb[attr][0].configure(state="disabled")
                self.bool_attr_rb[attr][1].configure(state="disabled")

        for attr, val in self.num_attr_checks.items():
            attr = attr[0]
            if val.get() and not self.auto_eval_var.get():
                self.num_attr_rb[attr][0].configure(state="normal")
                self.num_attr_rb[attr][1].configure(state="normal")
            else:
                self.num_attr_rb[attr][0].configure(state="disabled")
                self.num_attr_rb[attr][1].configure(state="disabled")

        self.p_val_slider.configure(state=("disabled" if not self.auto_eval_var.get() else "normal"))
        self.only_auto_eval_chk.configure(state=("disabled" if not self.auto_eval_var.get() else "normal"))

        if self.auto_eval_var.get() and self.only_auto_eval_var.get():
            self.min_entry.configure(state="disabled")
            self.max_entry.configure(state="disabled")
            self.entropia_chk.configure(state="disabled")
        else:
            self.min_entry.configure(state="normal")
            self.max_entry.configure(state="normal")
            self.entropia_chk.configure(state="normal")


    def _load_commands_right(self):
        self.right.columnconfigure(0, weight=1)
        self.right.columnconfigure(1, weight=1)
        self.right.columnconfigure(2, weight=1)

        self.noise_thr = tk.DoubleVar(value=0.2)
        ttk.Label(self.right, text="Noise Threshold").grid(row=0, column=0, sticky="ew")
        self.thr_slider = ttk.Scale(
                                    self.right,
                                    from_=0,
                                    to=1,
                                    orient='horizontal',
                                    command=self.slider_changed_thr,
                                    variable=self.noise_thr
                                    )
        self.thr_slider.grid(row=0, column=1, sticky="ew")
        self.thr_label = ttk.Label(self.right, text=self.get_thr_value())
        self.thr_label.grid(row=0, column=2, sticky="ew")

        ttk.Label(self.right).grid(row=1, column=0, sticky="ew")

        self.auto_eval_var = tk.BooleanVar()
        (ttk.Checkbutton(self.right, text="Auto Evaluation", variable=self.auto_eval_var, command=self.attr_check_con)
         .grid(row=2, column=0, sticky="nw"))

        self.only_auto_eval_var = tk.BooleanVar()
        self.only_auto_eval_chk = ttk.Checkbutton(self.right, text="Only sensible attributes",
                                                  variable=self.only_auto_eval_var,
                                                  command=self.attr_check_con)
        self.only_auto_eval_chk.grid(row=2, column=1, sticky="nw")
        self.only_auto_eval_chk.configure(state="disabled")

        self.p_val_var = tk.DoubleVar(value=0.010)
        ttk.Label(self.right, text="P Value").grid(row=3, column=0, sticky="ew")
        self.p_val_slider = ttk.Scale(
            self.right,
            from_=0,
            to=0.100,
            orient='horizontal',
            command=self.slider_changed_p_val,
            variable=self.p_val_var
        )
        self.p_val_slider.grid(row=3, column=1, sticky="ew")
        self.p_val_slider.configure(state="disabled")
        self.p_val_label = ttk.Label(self.right, text=self.get_p_val_value())
        self.p_val_label.grid(row=3, column=2, sticky="ew")

        ttk.Label(self.right).grid(row=4, column=0, sticky="ew")

        ttk.Label(self.right, text="Minimum number of attributes:").grid(row=5, column=0, sticky="nw")
        self.min_entry = ttk.Entry(self.right)
        self.min_entry.insert(0, "1")
        self.min_entry.grid(row=5, column=1, sticky="ew")
        ttk.Label(self.right, text="Maximum number of attributes:").grid(row=6, column=0, sticky="Nw")
        self.max_entry = ttk.Entry(self.right)
        self.max_entry.insert(0, "MAX")
        self.max_entry.grid(row=6, column=1, sticky="ew")

        self.entropia_var = tk.BooleanVar()
        self.entropia_chk = ttk.Checkbutton(self.right, text="Net Comparison with jbpt-pm-entropia",
                                            variable=self.entropia_var)
        self.entropia_chk.grid(row=7, column=0, sticky="ew")



    def get_thr_value(self):
        return '{: .2f}'.format(self.noise_thr.get())

    def slider_changed_thr(self, event):
        self.thr_label.configure(text=self.get_thr_value())


    def get_p_val_value(self):
        return '{: .3f}'.format(self.p_val_var.get())

    def slider_changed_p_val(self, event):
        self.p_val_label.configure(text=self.get_p_val_value())

    def _load_commands_bottom(self):
        self.compute_button = ttk.Button(self.bottom, text="Compute", command=self.compute)
        self.compute_button.pack()

    def compute(self):
        self.data.clear_data()
        self.show_loading("Computing...")

        def worker():
            try:
                self._comp_result = self._computation()
            except Exception as e:
                self._comp_result = e

        self._thread = threading.Thread(target=worker, daemon=True)
        self._thread.start()
        self.root.after(100, self._after_computation)


    def create_computation_window(self):
        self.compute_window = tk.Toplevel(self.root)
        self.compute_window.withdraw()
        self.compute_window.transient(self.root)
        self.compute_window.geometry("1280x720")
        self.compute_window.title("Results")
        self.compute_window.resizable(False, False)
        self.compute_window.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.compute_window.grab_set()


        self.compute_window.columnconfigure(0, weight=1)
        self.compute_window.rowconfigure(0, weight=8)
        self.compute_window.rowconfigure(1, weight=1)

        self.window_frame = tk.Frame(self.compute_window)
        self.window_frame.grid(row=0, sticky="nsew")

        canvas = tk.Canvas(self.window_frame)
        canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(self.window_frame, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")

        canvas.configure(yscrollcommand=scrollbar.set)

        self.result_frame = tk.Frame(canvas)
        canvas.create_window((0, 0), window=self.result_frame, anchor="nw")

        self.result_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        #self.compute_window.grab_set()
        if self.data.auto_eval_result is not None:
            self.print_auto_eval_result()
        if self.data.net_fitness_list is not None and self.data.powerset_list is not None:
            self.print_biased_eval_result()

        self.export_frame = ttk.Frame(self.compute_window)
        self.export_frame.grid(row=1, column=0)

        self.export_frame.rowconfigure(0, weight=1)
        self.export_frame.columnconfigure(0, weight=1)
        self.export_frame.columnconfigure(1, weight=1)
        self.export_frame.columnconfigure(2, weight=1)
        self.export_frame.columnconfigure(3, weight=1)

        self.csv_var = tk.BooleanVar(value=True)
        self.csv_chk = ttk.Checkbutton(self.export_frame, text="Export .csv file", variable=self.csv_var, command=self.can_exp)
        self.csv_chk.grid(row=0, column=0, sticky="w")

        self.pnml_var = tk.BooleanVar(value=True)
        self.pnml_chk = ttk.Checkbutton(self.export_frame, text="Export .pnml files", variable=self.pnml_var, command=self.can_exp)
        self.pnml_chk.grid(row=0, column=1, sticky="w")

        self.png_var = tk.BooleanVar(value=True)
        self.png_chk = ttk.Checkbutton(self.export_frame, text="Export .png files", variable=self.png_var, command=self.can_exp)
        self.png_chk.grid(row=0, column=2, sticky="w")

        self.export_button = ttk.Button(self.export_frame, text="Export data", command=self.export_files)
        self.export_button.grid(row=0, column=3, sticky="w")

        if self.only_auto_eval_var.get():
            self.csv_chk.configure(state="disabled")
            self.pnml_chk.configure(state="disabled")
            self.png_chk.configure(state="disabled")
            self.export_button.configure(state="disabled")


    def can_exp(self):
        if self.csv_var.get() or self.pnml_var.get() or self.png_var.get():
            self.export_button.configure(state="normal")
        else:
            self.export_button.configure(state="disabled")

    def export_files(self):
        folder = filedialog.askdirectory(title="Select folder")
        if not folder:
            return

        self.show_loading("Saving files...")

        def worker():
            try:
                if self.csv_var.get():
                    export_csv(self.data, folder, self.entropia_var.get())
                if self.pnml_var.get():
                    export_pnml(self.data, folder)
                if self.png_var.get():
                    export_png(self.data, folder)
                self._comp_result = "ok"
            except Exception as e:
                self._save_result = e

        self._thread = threading.Thread(target=worker, daemon=True)
        self._thread.start()
        self.root.after(100, self._after_save)

    def _after_save(self):
        if self._thread.is_alive():
            self.root.after(100, self._after_save)
            return

        self.hide_loading()
        if not self._comp_result == "ok":
            messagebox.showerror("Error", f"Error saving files:\n{self._comp_result}")
            return

    def on_closing(self):
        self.compute_window.grab_release()
        self.compute_window.destroy()

    def _fit(self, img, max_w, max_h):
        ratio = min(max_w / img.width, max_h / img.height, 1)
        return img.resize((int(img.width * ratio), int(img.height * ratio)), Image.Resampling.LANCZOS)


    def print_auto_eval_result(self):
        ttk.Label(self.result_frame, text="Auto Evaluation Results", font=("Arial", 14, "bold")).pack()

        for attr in self.data.attribute_keys_b:
            ttk.Label(self.result_frame, text=f"Current Attribute: {attr}").pack()

            img_t = Image.open(BytesIO(self.data.auto_eval_result[6][attr][0]))
            img_t = self._fit(img_t, 1200, 700)
            img_f = Image.open(BytesIO(self.data.auto_eval_result[6][attr][1]))
            img_f = self._fit(img_f, 1200, 700)

            img_t_label = ttk.Label(self.result_frame)
            img_t_label.pack(fill="both", expand=True)
            self.img_t_photo[attr] = ImageTk.PhotoImage(img_t)
            img_t_label.configure(image=self.img_t_photo[attr])

            img_f_label = ttk.Label(self.result_frame)
            img_f_label.pack(fill="both", expand=True)
            self.img_f_photo[attr] = ImageTk.PhotoImage(img_f)
            img_f_label.configure(image=self.img_f_photo[attr])

            net_log_info = "Log: True, Petri net: True"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[2][attr][0]}").pack()
            net_log_info = "Log: True, Petri net: False"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[2][attr][1]}").pack()
            net_log_info = "Log: False, Petri net: True"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[2][attr][2]}").pack()
            net_log_info = "Log: False, Petri net: False"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[2][attr][3]}").pack()

            ttk.Label(self.result_frame, text=f"P Value: {self.data.auto_eval_result[4][attr]}").pack()
            ttk.Label(self.result_frame, text="").pack()

        for attr, val in self.data.attribute_keys_n.items():
            ttk.Label(self.result_frame, text=f"Current Attribute: ({attr},{val})").pack()

            img_t = Image.open(BytesIO(self.data.auto_eval_result[7][attr][0]))
            img_t = self._fit(img_t, 1200, 700)
            img_f = Image.open(BytesIO(self.data.auto_eval_result[7][attr][1]))
            img_f = self._fit(img_f, 1200, 700)

            img_t_label = ttk.Label(self.result_frame)
            img_t_label.pack(fill="both", expand=True)
            self.img_t_photo[attr] = ImageTk.PhotoImage(img_t)
            img_t_label.configure(image=self.img_t_photo[attr])

            img_f_label = ttk.Label(self.result_frame)
            img_f_label.pack(fill="both", expand=True)
            self.img_f_photo[attr] = ImageTk.PhotoImage(img_f)
            img_f_label.configure(image=self.img_f_photo[attr])

            net_log_info = "Log: Lower than, Petri net: Lower than"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[3][attr][0]}").pack()
            net_log_info = "Log: Lower than, Petri net: Higher than"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[3][attr][1]}").pack()
            net_log_info = "Log: Higher than, Petri net: Lower than"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[3][attr][2]}").pack()
            net_log_info = "Log: Higher than, Petri net: Higher than"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.auto_eval_result[3][attr][3]}").pack()

            ttk.Label(self.result_frame, text=f"P Value: {self.data.auto_eval_result[5][attr]}").pack()
            ttk.Label(self.result_frame, text="").pack()

        ttk.Label(self.result_frame).pack()
        ttk.Label(self.result_frame, text=f"Boolean sensible attributes:").pack()
        ttk.Label(self.result_frame, text=f"{self.data.auto_eval_result[0]}").pack()
        ttk.Label(self.result_frame, text=f"Numeric sensible attributes:").pack()
        ttk.Label(self.result_frame, text=f"{self.data.auto_eval_result[1]}").pack()
        ttk.Label(self.result_frame).pack()

    def print_biased_eval_result(self):
        ttk.Label(self.result_frame, text="Biased Attributes Results", font=("Arial", 14, "bold")).pack()

        for i in range(0, len(self.data.powerset_list)):
            attr = self.data.powerset_list[i]

            ttk.Label(self.result_frame, text=f"Current Attributes: {attr}").pack()

            net_b = self.data.net_fitness_list[i][0]
            im_b = self.data.net_fitness_list[i][1]
            fm_b = self.data.net_fitness_list[i][2]
            img_b = Image.open(BytesIO(get_petri_net_image(net_b, im_b, fm_b)))
            img_b = self._fit(img_b, 1200, 700)

            net_u = self.data.net_fitness_list[i][3]
            im_u = self.data.net_fitness_list[i][4]
            fm_u = self.data.net_fitness_list[i][5]
            img_u = Image.open(BytesIO(get_petri_net_image(net_u, im_u, fm_u)))
            img_u = self._fit(img_u, 1200, 700)

            img_b_label = ttk.Label(self.result_frame)
            img_b_label.pack(fill="both", expand=True)
            self.img_b_photo.append(ImageTk.PhotoImage(img_b))
            img_b_label.configure(image=self.img_b_photo[i])

            img_u_label = ttk.Label(self.result_frame)
            img_u_label.pack(fill="both", expand=True)
            self.img_u_photo.append(ImageTk.PhotoImage(img_u))
            img_u_label.configure(image=self.img_u_photo[i])

            net_log_info = "Log: Biased, Petri net: Biased"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.net_fitness_list[i][6]}").pack()
            net_log_info = "Log: Biased, Petri net: Unbiased"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.net_fitness_list[i][7]}").pack()
            net_log_info = "Log: Unbiased, Petri net: Biased"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.net_fitness_list[i][8]}").pack()
            net_log_info = "Log: Unbiased, Petri net: Unbiased"
            ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.net_fitness_list[i][9]}").pack()

            if self.entropia_var.get():
                net_log_info = "jbpt-pm-entropia Precision and Recall (-emp and -emr)"
                ttk.Label(self.result_frame, text=f"{net_log_info} {self.data.entropia_list[i]}").pack()

            ttk.Label(self.result_frame).pack()


    def _computation(self):
        Data.noise_threshold = round(self.noise_thr.get(), 2)
        if self.auto_eval_var.get():
            self._auto_eval_computation()
            if not self.only_auto_eval_var.get():
                self._main_computation(self.data.auto_eval_result[0], self.data.auto_eval_result[1])
                if self.entropia_var.get():
                    self._entropia_computation()
        else:
            attr_keys_b = {}
            attr_keys_n = {}
            for attr, val in self.bool_attr_checks.items():
                if val.get():
                    attr_keys_b[attr] = self.bool_attr_tf[attr].get()
                    print(f"{attr}: {self.bool_attr_tf[attr].get()}")
            for (attr, thr), val in self.num_attr_checks.items():
                if val.get():
                    attr_keys_n[attr] = (self.num_attr_lm[attr].get(), thr)
                    print(f"{(attr, thr)}: {self.num_attr_lm[attr].get()}")
            self._main_computation(attr_keys_b, attr_keys_n)
            if self.entropia_var.get():
                self._entropia_computation()
        return "ok"

    def _main_computation(self, bool_attr, num_attr):
        mn = int(self.min_entry.get())
        mx = len(bool_attr) + len(num_attr) if self.max_entry.get() == "MAX" else int(self.max_entry.get())
        powerset_list, net_fitness_list = \
            get_filtered_log_boolean_biased_all_cases(self.data.log, bool_attr, num_attr, min_elem=mn, max_elem=mx)
        self.data.powerset_list = powerset_list
        self.data.net_fitness_list = net_fitness_list

    def _auto_eval_computation(self):
        log = self.data.log
        for attr, var in self.bool_attr_checks.items():
            if var.get():
                self.data.attribute_keys_b.append(attr)

        for (attr, thr), var in self.num_attr_checks.items():
            if var.get():
                self.data.attribute_keys_n[attr] = thr

        my_p_value = round(self.p_val_var.get(), 3)
        self.data.auto_eval_result = \
            seq_fitness_evaluator_p_val(log, self.data.attribute_keys_b, self.data.attribute_keys_n, p_value=my_p_value)

    def _entropia_computation(self):
        create_temp_folder()
        self.data.entropia_list = []
        for i in range(len(self.data.net_fitness_list)):
            net_b, im_b, fm_b = (self.data.net_fitness_list[i][0], self.data.net_fitness_list[i][1],
                                 self.data.net_fitness_list[i][2])
            net_u, im_u, fm_u = (self.data.net_fitness_list[i][3], self.data.net_fitness_list[i][4],
                                 self.data.net_fitness_list[i][5])
            create_folder(f"./temp/pn_{i}/")
            path_b = f"./temp/pn_{i}/pn_b.pnml"
            path_u = f"./temp/pn_{i}/pn_u.pnml"
            self.data.entropia_list.append(compare_nets(net_b, im_b, fm_b, net_u, im_u, fm_u, path_b, path_u))
        clear_temp_folder()



    def _after_computation(self):
        if self._thread.is_alive():
            self.root.after(100, self._after_computation)
            return

        self.hide_loading()
        if not self._comp_result == "ok":
            messagebox.showerror("Error", f"Error computing:\n{self._comp_result}")
            return

        self.show_loading("Loading results...")

        def worker():
            try:
                self.create_computation_window()
                self.compute_window.deiconify()
                self._comp_result = "ok"
            except Exception as e:
                self._comp_result = e

        self._thread = threading.Thread(target=worker, daemon=True)
        self._thread.start()
        self.root.after(100, self._after_results)


    def _after_results(self):
        if self._thread.is_alive():
            self.root.after(100, self._after_results)
            return

        self.hide_loading()
        if not self._comp_result == "ok":
            messagebox.showerror("Error", f"Error loading:\n{self._comp_result}")


root = tk.Tk()
GUI = GUI(root)
root.mainloop()
