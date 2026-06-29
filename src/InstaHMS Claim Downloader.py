import re
import os 
import sys
import threading
import queue
import pandas as pd
import tkinter as tk
import webbrowser
from pathlib import Path
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from PIL import Image, ImageTk


def resource_path(relative_path):
    """
    Returns absolute path for development and PyInstaller.
    """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


URL = "http://10.150.16.15/instahms/loginForm.do"
PROFILE_DIR = r"C:\Export_Data\chrome_profile"


class InstaDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Insta Claim Downloader")
        self.root.iconbitmap(resource_path("assets/app_icon.ico"))
        self.root.geometry("950x600")

        self.build_menu()

        self.log_queue = queue.Queue()
        self.claims_file = tk.StringVar()
        self.output_folder = tk.StringVar(value=r"C:\Export_Data\downloads")

        self.build_ui()
        self.root.after(300, self.process_log_queue)

    def build_menu(self):
        menu_bar = tk.Menu(self.root)

        help_menu = tk.Menu(menu_bar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        help_menu.add_separator()
        help_menu.add_command(label="Exit", command=self.root.quit)

        menu_bar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menu_bar)

    def show_about(self):
         messagebox.showinfo(
        "About Insta Claim Downloader",
        "Insta Claim Downloader\n\n"
        "Developed by Engineer Mohammad Abbarah\n\n"
        "Purpose:\n"
        "Automates downloading claim-related files from the Insta system.\n\n"
        "LinkedIn: www.linkedin.com/in/mhmd-abbarh\n"
        "GitHub: https://github.com/M7mdab"
    )

    def build_ui(self):
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="both", expand=True)
        """"
        logo = Image.open(resource_path("assets/logo_icon.png"))
        logo = logo.resize((64, 64))

        self.logo = ImageTk.PhotoImage(logo)

        logo_label = ttk.Label(frame, image=self.logo)
        logo_label.place(x=10, y=10)
        """
        ttk.Label(frame, text="Claims File:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.claims_file, width=80).grid(row=0, column=1, padx=5)
        ttk.Button(frame, text="Browse", command=self.browse_claims).grid(row=0, column=2)

        ttk.Label(frame, text="Output Folder:").grid(row=1, column=0, sticky="w", pady=8)
        ttk.Entry(frame, textvariable=self.output_folder, width=80).grid(row=1, column=1, padx=5)
        ttk.Button(frame, text="Browse", command=self.browse_output).grid(row=1, column=2)

        self.start_btn = ttk.Button(frame, text="Start", command=self.start_worker)
        self.start_btn.grid(row=2, column=1, sticky="w", pady=10)

        self.status_label = ttk.Label(frame, text="Status: Ready")
        self.status_label.grid(row=3, column=0, columnspan=3, sticky="w", pady=5)

        columns = ("claim_id", "status", "files", "message")
        self.table = ttk.Treeview(frame, columns=columns, show="headings", height=14)
        self.table.heading("claim_id", text="Claim ID")
        self.table.heading("status", text="Status")
        self.table.heading("files", text="Files")
        self.table.heading("message", text="Message")

        self.table.column("claim_id", width=180)
        self.table.column("status", width=120)
        self.table.column("files", width=80)
        self.table.column("message", width=520)

        self.table.grid(row=4, column=0, columnspan=3, sticky="nsew", pady=10)

        self.log_box = tk.Text(frame, height=10)
        self.log_box.grid(row=5, column=0, columnspan=3, sticky="nsew")

        footer = ttk.Label(
         frame,
         text="Developed by Engineer Mohammad Abbarah",
         foreground="gray"
          )

        footer.grid(row=6, column=0, columnspan=3, pady=5)

        frame.rowconfigure(4, weight=1)
        frame.columnconfigure(1, weight=1)

    def browse_claims(self):
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx *.xls"),
                ("All files", "*.*")
            ]
        )
        if file_path:
            self.claims_file.set(file_path)

    def browse_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_folder.set(folder)

    def gui_log(self, message):
        self.log_queue.put(("log", message))

    def update_result(self, claim_id, status, files, message):
        self.log_queue.put(("result", claim_id, status, files, message))

    def process_log_queue(self):
        while not self.log_queue.empty():
            item = self.log_queue.get()

            if item[0] == "log":
                msg = item[1]
                self.status_label.config(text=f"Status: {msg}")
                self.log_box.insert("end", msg + "\n")
                self.log_box.see("end")

            elif item[0] == "result":
                _, claim_id, status, files, message = item
                self.table.insert("", "end", values=(claim_id, status, files, message))

            elif item[0] == "done":
                self.start_btn.config(state="normal")
                self.status_label.config(text="Status: Done")

        self.root.after(300, self.process_log_queue)

    def start_worker(self):
        if not self.claims_file.get():
            messagebox.showerror("Error", "Please select claims file")
            return

        if not self.output_folder.get():
            messagebox.showerror("Error", "Please select output folder")
            return

        self.start_btn.config(state="disabled")
        thread = threading.Thread(target=self.run_downloader, daemon=True)
        thread.start()

    def run_downloader(self):
        try:
            downloader = InstaDownloader(
                claims_file=Path(self.claims_file.get()),
                base_dir=Path(self.output_folder.get()),
                gui_log=self.gui_log,
                update_result=self.update_result
            )
            downloader.run()
        except Exception as e:
            self.gui_log(f"FATAL ERROR: {e}")
        finally:
            self.log_queue.put(("done",))


class InstaDownloader:
        
    SKIP_SECTIONS = {
            "Registration Templates",
    }

    def __init__(self, claims_file, base_dir, gui_log, update_result):
        self.claims_file = claims_file
        self.base_dir = base_dir
        self.gui_log = gui_log
        self.update_result = update_result

        self.base_dir.mkdir(parents=True, exist_ok=True)

        self.log_file = self.base_dir / "download_log.txt"
        self.summary_file = self.base_dir / "summary.csv"
        self.op_codes_file = self.base_dir / "op_codes_found.txt"
        self.failed_file = self.base_dir / "failed_claims.txt"

    def log(self, message):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{now}] {message}"
        self.gui_log(line)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def write_line(self, path, text):
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")

    def write_summary(self, claim_id, status, files, message):
        exists = self.summary_file.exists()
        with open(self.summary_file, "a", encoding="utf-8") as f:
            if not exists:
                f.write("claim_id,status,files_downloaded,message\n")
            f.write(f'"{claim_id}","{status}","{files}","{message}"\n')

    def safe_name(self, name, max_len=120):
        name = str(name)
        name = re.sub(r'[<>:"/\\|?*]', "_", name)
        name = re.sub(r"\s+", " ", name).strip()
        return name[:max_len] or "Unknown"

    def is_file_line(self, text):
        return bool(re.search(r"\(\d{2}-\d{2}-\d{4}\)", text))

    def load_codes(self):
        if self.claims_file.suffix.lower() == ".csv":
            df = pd.read_csv(self.claims_file)
        elif self.claims_file.suffix.lower() in [".xlsx", ".xls"]:
            df = pd.read_excel(self.claims_file)
        else:
            raise Exception("Input file must be CSV or Excel")

        if "claim_id" not in df.columns:
            raise Exception("Input file must contain column: claim_id")

        codes = df["claim_id"].dropna().astype(str).str.strip().tolist()
        return [c for c in codes if c]

    def split_codes(self, codes):
         valid_codes = []

         for code in codes:
             if code.startswith("TMCCL") or code.startswith("TMCOP"):
                valid_codes.append(code)

                if code.startswith("TMCOP"):
                   self.write_line(self.op_codes_file, code)
                   self.log(f"OP code detected and will be processed: {code}")

         else:
                self.write_line(self.failed_file, f"{code} | INVALID_CODE_FORMAT")
                self.log(f"Invalid code skipped: {code}")

         return valid_codes

    def find_download_button(self, page):
        for frame in page.frames:
            try:
                btn = frame.get_by_role("button", name="Download")
                if btn.count() > 0:
                    return btn.first
            except:
                pass
        return None

    def get_documents_tree_text(self, page1):
        try:
            return page1.get_by_role("group", name="Documents").inner_text(timeout=5000)
        except:
            pass

        try:
            return page1.locator("fieldset").filter(has_text="Documents").nth(1).inner_text(timeout=5000)
        except:
            pass

        try:
            return page1.locator("fieldset").filter(has_text="Documents").last.inner_text(timeout=5000)
        except:
            pass

        raise Exception("Could not read Documents tree")

    def clean_tree_lines(self, tree_text):
        ignored = {
            "Documents",
            "ExpandAll",
            "CollapseAll",
            "Search",
            "Clear",
        }

        lines = []
        for raw_line in tree_text.splitlines():
            line = raw_line.strip()
            if line and line not in ignored:
                lines.append(line)

        return lines

    def open_claim_reconciliation(self, page):
        self.log("Opening Claim Reconciliation")

        page.wait_for_load_state("load", timeout=60000)
        page.wait_for_timeout(3000)

         # محاولة فتح القائمة
        try:
           page.get_by_role("button").first.click(timeout=10000)
           page.wait_for_timeout(1500)
        except Exception as e:
           self.log(f"Menu button click skipped/failed: {e}")

         # انتظار search menu
        search_box = page.get_by_role("textbox", name="search menu")
        search_box.wait_for(state="visible", timeout=60000)

        search_box.click()
        search_box.fill("cl")

        page.get_by_role("link", name="Claim Reconciliation").click(timeout=30000)
        page.wait_for_timeout(3000)

        self.log("Claim Reconciliation opened")

    def open_codification_page(self, page):

         self.log("Opening Codification page")

         try:
           page.get_by_role("button").first.click(timeout=5000)
         except:
           pass

         search_box = page.get_by_role("textbox", name="search menu")
         search_box.wait_for(state="visible", timeout=30000)
         search_box.click()
         search_box.fill("cod")

         page.get_by_role("link", name="Codification").click(timeout=10000)
         page.wait_for_timeout(2000)

         self.log("Codification page opened")


    def search_op_direct(self, page, op_id):
        self.log(f"[{op_id}] Searching OP directly")

        op_input = page.locator("#ps_visit")
        op_input.wait_for(state="visible", timeout=10000)
        op_input.click()
        op_input.fill(op_id)

        page.get_by_role("button", name="Find").click(timeout=10000)
        page.wait_for_timeout(2000)

        self.log(f"[{op_id}] OP search done")


    def open_emr_popup_from_codification(self, page, op_id):
        self.log(f"[{op_id}] Opening Visit EMR Search")

        with page.expect_popup(timeout=20000) as page1_info:
             page.get_by_role("link", name="Visit EMR Search").click(timeout=10000)

        page1 = page1_info.value
        page1.wait_for_load_state("load")
        page1.wait_for_timeout(2500)

        return page1

    def fill_claim_and_search(self, page, claim_id):
        claim_input = page.locator("input[name='claim_id'][type='text']").first
        claim_input.wait_for(state="attached", timeout=10000)
        claim_input.click(force=True)
        claim_input.fill(claim_id)

        page.get_by_role("button", name="Search").click()
        page.wait_for_timeout(3000)

    def clear_search(self, page):
        clear_link = page.get_by_role("cell", name="Search Clear", exact=True).get_by_role("link")
        clear_link.wait_for(state="visible", timeout=10000)
        clear_link.click()
        page.wait_for_timeout(3000)

    def search_claim(self, page, claim_id):
        self.log(f"[{claim_id}] First search")
        self.fill_claim_and_search(page, claim_id)

        self.log(f"[{claim_id}] Clear")
        self.clear_search(page)

        self.log(f"[{claim_id}] Second search")
        self.fill_claim_and_search(page, claim_id)

    def open_first_op_result(self, page, claim_id):
        self.log(f"[{claim_id}] Opening first OP result")

        cells = page.locator("td")
        count = cells.count()

        for i in range(count):
            try:
                text = cells.nth(i).inner_text().strip()
                if text.startswith("TMCOP"):
                    cells.nth(i).click()
                    page.wait_for_timeout(1500)
                    self.log(f"[{claim_id}] Opened OP: {text}")
                    return text
            except:
                pass

        raise Exception("No OP result found")

    def open_emr_popup(self, page, claim_id):
        self.log(f"[{claim_id}] Opening Codification")

        page.get_by_role("link", name="Codification").click(timeout=10000)
        page.wait_for_timeout(1000)

        self.log(f"[{claim_id}] Opening Visit EMR Search")

        with page.expect_popup(timeout=20000) as page1_info:
            page.get_by_role("link", name="Visit EMR Search").click(timeout=10000)

        page1 = page1_info.value
        page1.wait_for_load_state("load")
        page1.wait_for_timeout(2500)

        return page1

    def expand_all_tree(self, page1):
        try:
            page1.get_by_text("ExpandAll").click(timeout=5000)
            page1.wait_for_timeout(3000)
            self.log("ExpandAll clicked")
        except Exception as e:
            self.log(f"ExpandAll failed or not found: {e}")

    def parse_document_items(self, page1, claim_id):
        self.expand_all_tree(page1)

        tree_text = self.get_documents_tree_text(page1)
        lines = self.clean_tree_lines(tree_text)

        items = []
        current_section = "Unknown"
        seen_count = {}

        for line in lines:
            if self.is_file_line(line):
                key = line
                seen_count[key] = seen_count.get(key, 0) + 1
 
                items.append({
                    "section": current_section,
                    "file": line,
                    "index": seen_count[key] - 1
                })
            else:
                current_section = line

        self.log(f"[{claim_id}] Files detected: {len(items)}")
        return items

    def download_file(self, page1, claim_id, section_name, file_name, file_index=0):
        if section_name.strip() in self.SKIP_SECTIONS:
            self.log(f"[{claim_id}] Skipped section: {section_name} / {file_name}")
            return False

        claim_folder = self.base_dir / self.safe_name(claim_id)
        section_folder = claim_folder / self.safe_name(section_name)
        section_folder.mkdir(parents=True, exist_ok=True)

        self.log(f"[{claim_id}] Downloading: [{section_name}] {file_name} | index={file_index}")

        last_error = None

        for attempt in range(1, 4):
            try:
                links = page1.get_by_role("link", name=file_name, exact=True)
                links.nth(file_index).click(timeout=10000)

                page1.wait_for_timeout(2500)

                try:
                    page1.locator("#emrLoader").wait_for(state="hidden", timeout=10000)
                except:
                    pass

                btn = self.find_download_button(page1)

                if not btn:
                    self.log(f"[{claim_id}] No Download button: {file_name}")
                    return False

                with page1.expect_download(timeout=45000) as download_info:
                    btn.click(timeout=15000)

                download = download_info.value
                ext = Path(download.suggested_filename or "").suffix or ".pdf"

                base_file_name = self.safe_name(file_name)

                if file_index > 0:
                    base_file_name = f"{base_file_name}_{file_index + 1}"

                save_path = section_folder / f"{base_file_name}{ext}"

                counter = 1
                while save_path.exists():
                    save_path = section_folder / f"{base_file_name}_{counter}{ext}"
                    counter += 1

                download.save_as(str(save_path))
                self.log(f"[{claim_id}] Saved: {save_path}")

                return True

            except Exception as e:
                last_error = e
                self.log(f"[{claim_id}] Attempt {attempt} failed for [{section_name}] {file_name}: {e}")
                page1.wait_for_timeout(3000)

        raise Exception(str(last_error))
    
    def process_claim(self, page, claim_id):
        claim_folder = self.base_dir / self.safe_name(claim_id)
        claim_folder.mkdir(parents=True, exist_ok=True)

        self.log(f"========== START CLAIM {claim_id} ==========")

        search_claim_success = False
        emr_page = None
        success = 0
        failed = 0
        op_id = ""
        failed_details = []

        try:
            self.search_claim(page, claim_id)
            search_claim_success = True

            op_id = self.open_first_op_result(page, claim_id)
            emr_page = self.open_emr_popup(page, claim_id)

            items = self.parse_document_items(emr_page, claim_id)

            for item in items:
                try:
                    ok = self.download_file(
                        emr_page,
                        claim_id,
                        item["section"],
                        item["file"],
                        item.get("index", 0)
                    )

                    if ok:
                        success += 1
                    else:
                        failed += 1
                        failed_details.append(f"[{item['section']}] {item['file']}")

                    emr_page.wait_for_timeout(1000)

                except Exception as e:
                    failed += 1
                    failed_details.append(f"[{item['section']}] {item['file']} | {e}")
                    self.log(f"[{claim_id}] Error downloading [{item['section']}] {item['file']}: {e}")

            if failed_details:
                msg = f"Failed files count={failed}: " + " ; ".join(failed_details[:5])

                if len(failed_details) > 5:
                    msg += f" ; and {len(failed_details) - 5} more"

            else:
                msg = f"Done | OP={op_id} | Failed files count=0"

            self.update_result(claim_id, "SUCCESS", success, msg)
            self.write_summary(claim_id, "SUCCESS", success, msg)
            

        except Exception as e:
            msg = str(e)
            self.update_result(claim_id, "FAILED", success, msg)
            self.write_summary(claim_id, "FAILED", success, msg)
            self.write_line(self.failed_file, f"{claim_id} | {msg}")
            self.log(f"[{claim_id}] CLAIM FAILED: {msg}")

        finally:
            if emr_page:
                try:
                    emr_page.close()
                except:
                    pass

            self.log(f"========== END CLAIM {claim_id} | success={success}, failed={failed} ==========")

    def process_op(self, page, op_id):
        op_folder = self.base_dir / self.safe_name(op_id)
        op_folder.mkdir(parents=True, exist_ok=True)

        self.log(f"========== START OP {op_id} ==========")

        emr_page = None
        success = 0
        failed = 0
        failed_details = []

        try:
            self.open_codification_page(page)
            self.search_op_direct(page, op_id)

            emr_page = self.open_emr_popup_from_codification(page, op_id)

            items = self.parse_document_items(emr_page, op_id)

            for item in items:
                section = item["section"]
                file_name = item["file"]

                try:
                     ok = self.download_file(
                         emr_page,
                         op_id,
                         section,
                         file_name,
                         item.get("index", 0)
                    )

                     if ok:
                        success += 1
                     else:
                       failed += 1
                       failed_details.append(f"[{section}] {file_name}")

                     emr_page.wait_for_timeout(1000)

                except Exception as e:
                   failed += 1
                   failed_details.append(f"[{section}] {file_name} | {e}")
                   self.log(f"[{op_id}] Error downloading [{section}] {file_name}: {e}")

            if failed_details:
                msg = f"Failed files count={failed}: " + " ; ".join(failed_details[:5])

                if len(failed_details) > 5:
                    msg += f" ; and {len(failed_details) - 5} more"

            else:
                msg = "Done | Failed files count=0"
         
            self.update_result(op_id, "SUCCESS", success, msg)
            self.write_summary(op_id, "SUCCESS", success, msg)

        except Exception as e:
               msg = str(e)
               self.update_result(op_id, "FAILED", success, msg)
               self.write_summary(op_id, "FAILED", success, msg)
               self.write_line(self.failed_file, f"{op_id} | {msg}")
               self.log(f"[{op_id}] OP FAILED: {msg}")

        finally:
           if emr_page:
             try:
                emr_page.close()
             except:
                pass

           self.log(f"========== END OP {op_id} | success={success}, failed={failed} ==========")

    def reset_to_claim_page(self, page):
        try:
            page.bring_to_front()
            page.get_by_role("link", name="Claim Reconciliation").click(timeout=5000)
            page.wait_for_timeout(2000)
            return True
        except:
            pass

        try:
            self.open_claim_reconciliation(page)
            return True
        except Exception as e:
            self.log(f"Reset to Claim Reconciliation failed: {e}")
            return False

    def run(self):
        codes = self.load_codes()
        claim_ids = self.split_codes(codes)

        self.log(f"Total input codes: {len(codes)}")
        self.log(f"Valid claim IDs loaded: {len(claim_ids)}")

        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
               executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               user_data_dir=PROFILE_DIR,
               headless=False,
               ignore_https_errors=True,
               accept_downloads=True
                 )

            try:
                page = context.new_page()
                page.goto(URL)

                self.log("Browser opened. Please login manually.")
                self.log("Waiting up to 5 minutes for login...")

                # انتظر حتى يخرج من صفحة login
                page.wait_for_function(
                  "() => !window.location.href.includes('loginForm.do') && !window.location.href.includes('login.do')",
                  timeout=300000
                )

                page.wait_for_timeout(5000)

                self.log("Login detected. Continuing...")

                self.open_claim_reconciliation(page)

                for code in claim_ids:
                    if code.startswith("TMCCL"):
                        self.process_claim(page, code)
                        page.wait_for_timeout(1500)
                        self.reset_to_claim_page(page)

                    elif code.startswith("TMCOP"):
                        self.process_op(page, code)
                        page.wait_for_timeout(1500)
                        self.reset_to_claim_page(page)

                self.log("ALL DONE")

            finally:
                context.close()


if __name__ == "__main__":
    root = tk.Tk()
    app = InstaDownloaderGUI(root)
    root.mainloop()