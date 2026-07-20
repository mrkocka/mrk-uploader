from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from .database import ServerProfile, ServerRepository
from .paths import get_asset_path, get_database_path
from .uploader import upload_file


DEFAULT_USER = "radius"
DEFAULT_HOST = "192.168.10.29"
DEFAULT_PORT = 22


class SCPUploaderApp:
    def __init__(self, master: tk.Tk):
        self.master = master
        self.master.title("MRK Uploader")
        self.master.geometry("680x460")

        self.repository = ServerRepository(get_database_path())
        self.selected_file: Path | None = None
        self.event_queue: queue.Queue[tuple[str, object]] = queue.Queue()

        self._build_layout()
        self.refresh_server_dropdown()
        self.master.after(100, self._process_events)

    def _build_layout(self) -> None:
        top_frame = tk.Frame(self.master)
        top_frame.pack(fill="x", padx=10, pady=(8, 0))

        self.server_dropdown_var = tk.StringVar(value="Válassz célt")
        self.server_dropdown_menu = tk.OptionMenu(top_frame, self.server_dropdown_var, "Válassz célt")
        self.server_dropdown_menu.pack(side="left")

        tk.Button(top_frame, text="Lista", command=self.open_list_window).pack(side="right", padx=(0, 5))
        tk.Button(top_frame, text="+", command=self.open_settings_window).pack(side="right")

        self.browse_button = tk.Button(
            self.master,
            text="Fájl kiválasztása (.zip / .rar)",
            command=self.select_file,
        )
        self.browse_button.pack(pady=(22, 10))

        self.selected_file_label = tk.Label(self.master, text="Nincs fájl kiválasztva")
        self.selected_file_label.pack()

        self.upload_button = tk.Button(self.master, text="Feltöltés indítása", command=self.start_upload)
        self.upload_button.pack(pady=10)

        self.progress = ttk.Progressbar(self.master, orient="horizontal", length=520, mode="determinate")
        self.progress.pack(pady=5)

        self.log_area = scrolledtext.ScrolledText(self.master, width=78, height=12, state="disabled")
        self.log_area.pack(padx=10, pady=10, fill="both", expand=True)

    def refresh_server_dropdown(self) -> None:
        profiles = self.repository.list_profiles()
        names = ["Válassz célt"] + [profile.name for profile in profiles]

        menu = self.server_dropdown_menu["menu"]
        menu.delete(0, "end")
        for name in names:
            menu.add_command(label=name, command=lambda value=name: self.server_dropdown_var.set(value))

        if self.server_dropdown_var.get() not in names:
            self.server_dropdown_var.set("Válassz célt")

    def open_settings_window(self) -> None:
        self._open_profile_editor()

    def _open_profile_editor(self, profile: ServerProfile | None = None, parent_window: tk.Toplevel | None = None) -> None:
        editor = tk.Toplevel(self.master)
        editor.title("Szerver szerkesztése" if profile else "Új szerver")
        editor.geometry("340x410")

        name_var = tk.StringVar(value=profile.name if profile else "")
        ip_var = tk.StringVar(value=profile.ip if profile else DEFAULT_HOST)
        port_var = tk.StringVar(value=str(profile.port if profile else DEFAULT_PORT))
        user_var = tk.StringVar(value=profile.user if profile else DEFAULT_USER)
        password_var = tk.StringVar(value=profile.password if profile else "")
        remote_path_var = tk.StringVar(value=profile.remote_path if profile else "")

        fields = [
            ("Szerver név", name_var, False),
            ("IP cím / host", ip_var, False),
            ("Port", port_var, False),
            ("Felhasználónév", user_var, False),
            ("Jelszó", password_var, True),
            ("Célmappa", remote_path_var, False),
        ]

        for label, var, is_password in fields:
            tk.Label(editor, text=label).pack(pady=(10, 0))
            entry_options = {"textvariable": var, "width": 32}
            if is_password:
                entry_options["show"] = "*"
            entry = tk.Entry(editor, **entry_options)
            entry.pack()

        def save_profile() -> None:
            name = name_var.get().strip()
            ip = ip_var.get().strip()
            user = user_var.get().strip()
            password = password_var.get().strip()
            remote_path = remote_path_var.get().strip()

            try:
                port = int(port_var.get().strip())
            except ValueError:
                messagebox.showwarning("Hibás port", "A port csak szám lehet.")
                return

            if not name or not ip or not user or not password:
                messagebox.showwarning("Hiányzó mezők", "Kérlek, tölts ki minden kötelező mezőt.")
                return

            if profile:
                self.repository.update_profile(profile.id, name, ip, port, user, password, remote_path)
                self.log(f"Szerver frissítve: {name}")
            else:
                self.repository.add_profile(name, ip, port, user, password, remote_path)
                self.log(f"Új szerver elmentve: {name}")

            editor.destroy()
            self.refresh_server_dropdown()
            if parent_window:
                self.refresh_list_window(parent_window)

        tk.Button(editor, text="Mentés", command=save_profile).pack(pady=16)

    def log(self, message: str) -> None:
        self.log_area.config(state="normal")
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.yview(tk.END)
        self.log_area.config(state="disabled")

    def select_file(self) -> None:
        file_path = filedialog.askopenfilename(filetypes=[("Tömörített fájlok", "*.zip *.rar")])
        if file_path:
            self.selected_file = Path(file_path)
            self.selected_file_label.config(text=self.selected_file.name)
            self.log(f"Kiválasztott fájl: {self.selected_file.name}")

    def start_upload(self) -> None:
        if not self.selected_file:
            messagebox.showwarning("Nincs fájl kiválasztva", "Előbb válassz ki egy fájlt.")
            return

        selected_server_name = self.server_dropdown_var.get()
        if selected_server_name == "Válassz célt":
            messagebox.showwarning("Nincs cél kiválasztva", "Előbb válassz ki egy szervert.")
            return

        profile = self.repository.get_profile_by_name(selected_server_name)
        if not profile:
            messagebox.showerror("Hiányzó szerver", "Nem található a kiválasztott szerver.")
            return

        self.progress["value"] = 0
        self.upload_button.config(state="disabled")
        self.log(f"Feltöltés indult: {self.selected_file.name} -> {profile.name}")

        thread = threading.Thread(target=self._upload_file_thread, args=(profile, self.selected_file), daemon=True)
        thread.start()

    def _upload_file_thread(self, profile: ServerProfile, local_file: Path) -> None:
        try:
            remote_file = upload_file(
                profile,
                local_file,
                lambda percent: self.event_queue.put(("progress", percent)),
            )
            self.event_queue.put(("success", remote_file))
        except Exception as exc:
            self.event_queue.put(("error", str(exc)))

    def _process_events(self) -> None:
        while True:
            try:
                event, payload = self.event_queue.get_nowait()
            except queue.Empty:
                break

            if event == "progress":
                self.progress["value"] = payload
            elif event == "success":
                self.progress["value"] = 100
                self.upload_button.config(state="normal")
                self.server_dropdown_var.set("Válassz célt")
                self.log(f"Feltöltés sikeres: {payload}")
            elif event == "error":
                self.upload_button.config(state="normal")
                self.log(f"Hiba történt: {payload}")

        self.master.after(100, self._process_events)

    def open_list_window(self) -> None:
        list_win = tk.Toplevel(self.master)
        list_win.title("Szerverlista")
        list_win.geometry("860x420")
        list_win.minsize(860, 420)

        headers = ["Név", "IP", "Port", "Felhasználó", "Célmappa", "Jelszó", "", ""]
        for idx, text in enumerate(headers):
            tk.Label(list_win, text=text, font=("Arial", 10, "bold")).grid(
                row=0,
                column=idx,
                padx=5,
                pady=5,
                sticky="w",
            )

        self.refresh_list_window(list_win)

    def refresh_list_window(self, list_win: tk.Toplevel) -> None:
        for widget in list_win.grid_slaves():
            if int(widget.grid_info()["row"]) > 0:
                widget.destroy()

        for row_idx, profile in enumerate(self.repository.list_profiles(), start=1):
            masked_password = "*" * len(profile.password)
            values = [
                profile.name,
                profile.ip,
                profile.port,
                profile.user,
                profile.remote_path or f"/home/{profile.user}",
                masked_password,
            ]

            for column_idx, value in enumerate(values):
                tk.Label(list_win, text=value).grid(row=row_idx, column=column_idx, padx=5, sticky="w")

            tk.Button(
                list_win,
                text="Szerkesztés",
                command=lambda profile_id=profile.id: self.edit_server(profile_id, list_win),
            ).grid(row=row_idx, column=6, padx=5, pady=2)
            tk.Button(
                list_win,
                text="Törlés",
                command=lambda profile_id=profile.id: self.delete_server(profile_id, list_win),
            ).grid(row=row_idx, column=7, padx=5, pady=2)

    def edit_server(self, profile_id: int, parent_window: tk.Toplevel) -> None:
        profile = self.repository.get_profile(profile_id)
        if not profile:
            messagebox.showerror("Hiba", "A szerver már nem található.")
            self.refresh_list_window(parent_window)
            return

        self._open_profile_editor(profile, parent_window)

    def delete_server(self, profile_id: int, parent_window: tk.Toplevel) -> None:
        if messagebox.askyesno("Megerősítés", "Biztosan törölni szeretnéd ezt a szervert?"):
            self.repository.delete_profile(profile_id)
            self.refresh_server_dropdown()
            self.refresh_list_window(parent_window)


def run() -> None:
    root = tk.Tk()
    icon_path = get_asset_path("mrk-uploader.png")
    if icon_path.exists():
        try:
            icon = tk.PhotoImage(file=icon_path)
            root._icon = icon
            root.iconphoto(True, icon)
        except tk.TclError:
            pass

    SCPUploaderApp(root)
    root.mainloop()
