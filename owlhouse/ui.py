import json
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import *
from . import storage
from .security import set_secret, get_secret, delete_secret
from .providers import call_account
from .browser import BrowserManager

DARK = """
QWidget{background:#171b26;color:#e8edf7;font-size:13px}
QMainWindow{background:#111520}
QFrame#sidebar{background:#111520;border-right:1px solid #2b3345}
QPushButton{background:#283247;border:1px solid #39465e;border-radius:8px;padding:8px 12px}
QPushButton:hover{background:#35435d}
QPushButton#primary{background:#526fe5;border:0;font-weight:600}
QLineEdit,QTextEdit,QComboBox,QPlainTextEdit{background:#20283a;border:1px solid #3b465d;border-radius:7px;padding:7px;selection-background-color:#526fe5}
QTableWidget,QListWidget{background:#1d2535;border:1px solid #303b51;gridline-color:#303b51}
QHeaderView::section{background:#283247;padding:7px;border:0}
QTabWidget::pane{border:1px solid #303b51;border-radius:8px}
QTabBar::tab{background:#20283a;padding:10px 16px;margin:2px;border-radius:6px}
QTabBar::tab:selected{background:#526fe5}
QLabel#muted{color:#9aa8c0}
QGroupBox{border:1px solid #344057;border-radius:8px;margin-top:12px;padding:10px}
QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 4px}
"""
LIGHT = """
QWidget{background:#f4f6fb;color:#20283a;font-size:13px}
QMainWindow{background:#edf0f7}
QFrame#sidebar{background:#ffffff;border-right:1px solid #dce2ed}
QPushButton{background:#e8edf7;border:1px solid #d2dbea;border-radius:8px;padding:8px 12px}
QPushButton:hover{background:#dce5f5}
QPushButton#primary{background:#4263d8;color:white;border:0;font-weight:600}
QLineEdit,QTextEdit,QComboBox,QPlainTextEdit{background:white;border:1px solid #d5ddeb;border-radius:7px;padding:7px}
QTableWidget,QListWidget{background:white;border:1px solid #d5ddeb}
QHeaderView::section{background:#e8edf7;padding:7px;border:0}
QTabWidget::pane{border:1px solid #d5ddeb;border-radius:8px}
QTabBar::tab{background:#e8edf7;padding:10px 16px;margin:2px;border-radius:6px}
QTabBar::tab:selected{background:#4263d8;color:white}
QLabel#muted{color:#68758c}
QGroupBox{border:1px solid #d5ddeb;border-radius:8px;margin-top:12px;padding:10px}
QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 4px}
"""

class Worker(QThread):
    done=Signal(str)
    failed=Signal(str)
    def __init__(self, fn):
        super().__init__(); self.fn=fn
    def run(self):
        try: self.done.emit(self.fn())
        except Exception as e: self.failed.emit(str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        storage.init_db()
        self.browser=BrowserManager()
        self.dark=True
        self.setWindowTitle("Owlhouse Studio — Muse & Gemini AI Manager")
        self.resize(1420,900)
        self.build_ui()
        self.apply_theme()
        self.refresh_all()

    def build_ui(self):
        central=QWidget(); self.setCentralWidget(central)
        outer=QHBoxLayout(central); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side=QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(220)
        sl=QVBoxLayout(side); sl.setContentsMargins(16,22,16,16)
        logo=QLabel("🦉  OWLHOUSE"); logo.setFont(QFont("Segoe UI",16,QFont.Bold)); sl.addWidget(logo)
        sub=QLabel("AI CONTROL STUDIO"); sub.setObjectName("muted"); sl.addWidget(sub); sl.addSpacing(20)
        self.nav=QListWidget()
        for x in ["Tổng quan","Tài khoản","Chat AI","Điều phối","Pipeline","Workflow","Cài đặt"]:
            self.nav.addItem(x)
        self.nav.setCurrentRow(0); self.nav.currentRowChanged.connect(self.change_page)
        sl.addWidget(self.nav); sl.addStretch()
        sl.addWidget(QLabel("Muse  •  Gemini  •  Local-first"))
        outer.addWidget(side)
        right=QVBoxLayout(); right.setContentsMargins(22,18,22,18)
        top=QHBoxLayout()
        self.page_title=QLabel("Tổng quan"); self.page_title.setFont(QFont("Segoe UI",20,QFont.Bold))
        top.addWidget(self.page_title); top.addStretch()
        self.theme_btn=QPushButton("☀ / ☾  Giao diện"); self.theme_btn.clicked.connect(self.toggle_theme)
        top.addWidget(self.theme_btn); right.addLayout(top)
        self.pages=QStackedWidget()
        self.pages.addWidget(self.dashboard_page())
        self.pages.addWidget(self.accounts_page())
        self.pages.addWidget(self.chat_page())
        self.pages.addWidget(self.orchestrator_page())
        self.pages.addWidget(self.pipeline_page())
        self.pages.addWidget(self.workflow_page())
        self.pages.addWidget(self.settings_page())
        right.addWidget(self.pages)
        outer.addLayout(right,1)

    def panel(self,title,desc=None):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(0,14,0,0)
        h=QLabel(title); h.setFont(QFont("Segoe UI",15,QFont.Bold)); l.addWidget(h)
        if desc:
            d=QLabel(desc); d.setObjectName("muted"); l.addWidget(d)
        return w,l

    def dashboard_page(self):
        w,l=self.panel("Trung tâm điều khiển","Theo dõi nhanh các kết nối và công việc của bạn.")
        cards=QHBoxLayout()
        self.stat_accounts=self.stat_card("Tài khoản","0 / 20")
        self.stat_tasks=self.stat_card("Công việc","0")
        self.stat_done=self.stat_card("Hoàn thành","0")
        for c in [self.stat_accounts,self.stat_tasks,self.stat_done]: cards.addWidget(c)
        l.addLayout(cards)
        group=QGroupBox("Bắt đầu nhanh"); gl=QVBoxLayout(group)
        for txt,cb in [("＋  Thêm tài khoản AI",lambda:self.nav.setCurrentRow(1)),
                       ("✉  Mở Chat AI",lambda:self.nav.setCurrentRow(2)),
                       ("⇄  Thiết lập điều phối Muse ↔ Gemini",lambda:self.nav.setCurrentRow(3)),
                       ("▦  Quản lý Pipeline",lambda:self.nav.setCurrentRow(4))]:
            b=QPushButton(txt); b.clicked.connect(cb); gl.addWidget(b)
        l.addWidget(group); l.addStretch()
        return w

    def stat_card(self,title,value):
        box=QGroupBox(title); lay=QVBoxLayout(box)
        label=QLabel(value); label.setFont(QFont("Segoe UI",22,QFont.Bold)); lay.addWidget(label)
        box.value_label=label
        return box

    def accounts_page(self):
        w,l=self.panel("Quản lý tài khoản","Tối đa 20 hồ sơ Muse và Gemini. API key lưu trong Windows Credential Manager.")
        row=QHBoxLayout()
        self.account_table=QTableWidget(0,7)
        self.account_table.setHorizontalHeaderLabels(["ID","Tên","Provider","Mode","Model","Trạng thái","URL / Base URL"])
        self.account_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.account_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.account_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        l.addWidget(self.account_table)
        buttons=QHBoxLayout()
        for text,fn in [("＋ Thêm",self.add_account_dialog),("✎ Sửa",self.edit_account_dialog),
                        ("Mở Web",self.open_selected_web),("Xóa",self.remove_account),("↻ Làm mới",self.refresh_accounts)]:
            b=QPushButton(text); b.clicked.connect(fn); buttons.addWidget(b)
        l.addLayout(buttons)
        note=QLabel("Web mode: mở Chromium profile riêng để đăng nhập thủ công. API mode: dùng Gemini API hoặc Muse endpoint tương thích OpenAI.")
        note.setObjectName("muted"); note.setWordWrap(True); l.addWidget(note)
        return w

    def accounts(self): return storage.list_accounts()
    def selected_account(self):
        row=self.account_table.currentRow()
        if row<0: return None
        aid=int(self.account_table.item(row,0).text())
        return next((a for a in self.accounts() if a["id"]==aid),None)

    def add_account_dialog(self, account=None):
        editing=account is not None
        if not editing and len(self.accounts())>=20:
            QMessageBox.warning(self,"Đã đạt giới hạn","Bạn chỉ có thể quản lý tối đa 20 tài khoản."); return
        d=QDialog(self); d.setWindowTitle("Tài khoản AI"); form=QFormLayout(d)
        name=QLineEdit(account["name"] if editing else "")
        provider=QComboBox(); provider.addItems(["Muse","Gemini"])
        mode=QComboBox(); mode.addItems(["API","Web"])
        model=QLineEdit(account.get("model","") if editing else "")
        base=QLineEdit(account.get("base_url","") if editing else "")
        url=QLineEdit(account.get("web_url","") if editing else "")
        secret=QLineEdit(); secret.setEchoMode(QLineEdit.Password); secret.setPlaceholderText("Nhập API key (để trống nếu giữ key cũ)")
        if editing:
            provider.setCurrentText(account["provider"]); mode.setCurrentText(account["mode"])
        form.addRow("Tên hiển thị",name); form.addRow("Nền tảng",provider); form.addRow("Phương thức",mode)
        form.addRow("Model",model); form.addRow("Muse API Base URL",base); form.addRow("Web URL",url); form.addRow("API key",secret)
        hint=QLabel("Gemini API: model ví dụ gemini-2.5-flash. Muse API: endpoint phải tương thích /chat/completions.")
        hint.setWordWrap(True); form.addRow(hint)
        def toggle():
            is_api=mode.currentText()=="API"; model.setEnabled(is_api); base.setEnabled(is_api and provider.currentText()=="Muse")
            url.setEnabled(not is_api); secret.setEnabled(is_api)
        mode.currentTextChanged.connect(toggle); provider.currentTextChanged.connect(toggle); toggle()
        btn=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); form.addRow(btn)
        btn.accepted.connect(d.accept); btn.rejected.connect(d.reject)
        if d.exec()!=QDialog.Accepted: return
        if not name.text().strip():
            QMessageBox.warning(self,"Thiếu thông tin","Vui lòng nhập tên tài khoản."); return
        data={"name":name.text().strip(),"provider":provider.currentText(),"mode":mode.currentText(),
              "model":model.text().strip(),"base_url":base.text().strip(),"web_url":url.text().strip()}
        try:
            aid=storage.save_account(data, account["id"] if editing else None)
            if secret.text().strip(): set_secret(aid,secret.text().strip())
        except Exception as e:
            QMessageBox.critical(self,"Không lưu được",str(e)); return
        self.refresh_all()

    def edit_account_dialog(self):
        a=self.selected_account()
        if not a: QMessageBox.information(self,"Chọn tài khoản","Hãy chọn một tài khoản."); return
        self.add_account_dialog(a)

    def remove_account(self):
        a=self.selected_account()
        if not a: return
        if QMessageBox.question(self,"Xóa tài khoản",f"Xóa {a['name']} khỏi danh sách?")!=QMessageBox.Yes: return
        delete_secret(a["id"]); storage.delete_account(a["id"]); self.refresh_all()

    def open_selected_web(self):
        a=self.selected_account()
        if not a: return
        if a["mode"]!="Web":
            QMessageBox.information(self,"Không phải Web","Chọn tài khoản có phương thức Web."); return
        try: self.browser.open_profile(a["id"],a["web_url"])
        except Exception as e: QMessageBox.critical(self,"Không mở được trình duyệt",str(e))

    def refresh_accounts(self):
        if not hasattr(self,"account_table"): return
        data=self.accounts(); self.account_table.setRowCount(len(data))
        for r,a in enumerate(data):
            vals=[a["id"],a["name"],a["provider"],a["mode"],a["model"],"Đã cấu hình",
                  a["base_url"] if a["mode"]=="API" else a["web_url"]]
            for c,v in enumerate(vals): self.account_table.setItem(r,c,QTableWidgetItem(str(v)))

    def api_accounts(self, provider=None):
        return [a for a in self.accounts() if a["mode"]=="API" and (provider is None or a["provider"]==provider)]

    def chat_page(self):
        w,l=self.panel("Chat AI","Gửi yêu cầu đến tài khoản API. Web mode mở trình duyệt riêng và thao tác thủ công.")
        bar=QHBoxLayout(); self.chat_account=QComboBox(); bar.addWidget(QLabel("Tài khoản:")); bar.addWidget(self.chat_account,1)
        l.addLayout(bar)
        self.chat_output=QTextEdit(); self.chat_output.setReadOnly(True); l.addWidget(self.chat_output,1)
        self.chat_input=QPlainTextEdit(); self.chat_input.setPlaceholderText("Nhập yêu cầu cho Muse hoặc Gemini…"); self.chat_input.setMaximumHeight(110); l.addWidget(self.chat_input)
        row=QHBoxLayout(); self.chat_send=QPushButton("Gửi yêu cầu"); self.chat_send.setObjectName("primary"); self.chat_send.clicked.connect(self.send_chat)
        row.addWidget(self.chat_send); row.addStretch(); l.addLayout(row)
        return w

    def send_chat(self):
        idx=self.chat_account.currentData()
        a=next((x for x in self.accounts() if x["id"]==idx),None)
        prompt=self.chat_input.toPlainText().strip()
        if not a or not prompt: return
        key=get_secret(a["id"])
        if not key: QMessageBox.warning(self,"Thiếu API key","Tài khoản này chưa có API key trong Credential Manager."); return
        self.chat_input.clear(); self.chat_output.append(f"<b>Bạn → {a['name']}</b><br>{prompt}")
        self.chat_send.setEnabled(False)
        storage.add_message(a["id"],"user",prompt)
        self.worker=Worker(lambda:call_account(a,key,prompt))
        self.worker.done.connect(lambda result:self.chat_result(a,result))
        self.worker.failed.connect(self.chat_error)
        self.worker.start()

    def chat_result(self,a,result):
        self.chat_output.append(f"<b>{a['name']}</b><br>{result}<br><hr>")
        storage.add_message(a["id"],"assistant",result); self.chat_send.setEnabled(True)

    def chat_error(self,error):
        self.chat_output.append(f"<span style='color:#e66'>Lỗi: {error}</span>")
        self.chat_send.setEnabled(True)

    def orchestrator_page(self):
        w,l=self.panel("Điều phối đa trợ lý","Chạy tuần tự: AI thứ nhất tạo kết quả, AI thứ hai phản biện/tổng hợp.")
        form=QFormLayout()
        self.orch_first=QComboBox(); self.orch_second=QComboBox()
        form.addRow("Bước 1 — thực hiện",self.orch_first); form.addRow("Bước 2 — kiểm tra",self.orch_second)
        l.addLayout(form)
        self.orch_prompt=QPlainTextEdit(); self.orch_prompt.setPlaceholderText("Mô tả nhiệm vụ cần điều phối…"); self.orch_prompt.setMaximumHeight(120); l.addWidget(self.orch_prompt)
        self.orch_output=QTextEdit(); self.orch_output.setReadOnly(True); l.addWidget(self.orch_output,1)
        self.orch_run=QPushButton("▶ Chạy điều phối"); self.orch_run.setObjectName("primary"); self.orch_run.clicked.connect(self.run_orchestration); l.addWidget(self.orch_run)
        return w

    def run_orchestration(self):
        ids=[self.orch_first.currentData(),self.orch_second.currentData()]
        accs=[next((a for a in self.accounts() if a["id"]==i),None) for i in ids]
        prompt=self.orch_prompt.toPlainText().strip()
        if not prompt or not all(accs) or ids[0]==ids[1]:
            QMessageBox.warning(self,"Thiếu cấu hình","Chọn hai tài khoản API khác nhau và nhập nhiệm vụ."); return
        keys=[get_secret(a["id"]) for a in accs]
        if not all(keys):
            QMessageBox.warning(self,"Thiếu API key","Cả hai tài khoản cần có API key."); return
        self.orch_run.setEnabled(False); self.orch_output.setPlainText("Đang chạy bước 1…")
        def job():
            first=call_account(accs[0],keys[0],prompt)
            second_prompt=("Bạn là trợ lý kiểm định. Hãy đánh giá, phát hiện sai sót và cải thiện kết quả dưới đây. "
                           "Nêu rõ giả định và điểm chưa chắc chắn.\\n\\nYÊU CẦU GỐC:\\n"+prompt+
                           "\\n\\nKẾT QUẢ BƯỚC 1:\\n"+first)
            second=call_account(accs[1],keys[1],second_prompt)
            return "=== BƯỚC 1: "+accs[0]["name"]+" ===\\n"+first+"\\n\\n=== BƯỚC 2: "+accs[1]["name"]+" ===\\n"+second
        self.worker=Worker(job); self.worker.done.connect(self.orch_done); self.worker.failed.connect(self.orch_error); self.worker.start()

    def orch_done(self,result):
        self.orch_output.setPlainText(result); self.orch_run.setEnabled(True)
    def orch_error(self,e):
        self.orch_output.setPlainText("Lỗi điều phối: "+e); self.orch_run.setEnabled(True)

    def pipeline_page(self):
        w,l=self.panel("Pipeline Kanban","Quản lý tiến độ công việc theo 6 trạng thái.")
        row=QHBoxLayout()
        self.task_title=QLineEdit(); self.task_title.setPlaceholderText("Tên công việc")
        self.task_details=QLineEdit(); self.task_details.setPlaceholderText("Mô tả ngắn")
        self.task_status=QComboBox(); self.task_status.addItems(storage.STATUSES)
        add=QPushButton("＋ Thêm thẻ"); add.clicked.connect(self.add_task)
        row.addWidget(self.task_title,2); row.addWidget(self.task_details,3); row.addWidget(self.task_status); row.addWidget(add); l.addLayout(row)
        self.kanban=QTableWidget(0,6); self.kanban.setHorizontalHeaderLabels(storage.STATUSES)
        self.kanban.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.kanban.setSelectionBehavior(QAbstractItemView.SelectItems); l.addWidget(self.kanban,1)
        actions=QHBoxLayout(); self.move_status=QComboBox(); self.move_status.addItems(storage.STATUSES)
        b=QPushButton("Chuyển thẻ đang chọn"); b.clicked.connect(self.move_task)
        d=QPushButton("Xóa thẻ"); d.clicked.connect(self.delete_selected_task)
        actions.addWidget(QLabel("Trạng thái mới:")); actions.addWidget(self.move_status); actions.addWidget(b); actions.addWidget(d); actions.addStretch()
        l.addLayout(actions); return w

    def add_task(self):
        t=self.task_title.text().strip()
        if not t: return
        storage.add_task(t,self.task_details.text().strip(),self.task_status.currentText())
        self.task_title.clear(); self.task_details.clear(); self.refresh_pipeline(); self.refresh_dashboard()

    def refresh_pipeline(self):
        if not hasattr(self,"kanban"): return
        tasks=storage.list_tasks(); self.kanban.setRowCount(max(8,len(tasks)))
        for c,status in enumerate(storage.STATUSES):
            matches=[x for x in tasks if x["status"]==status]
            for r in range(self.kanban.rowCount()):
                item=QTableWidgetItem("")
                if r<len(matches):
                    task=matches[r]; item=QTableWidgetItem(task["title"]+"\\n"+task["details"])
                    item.setData(Qt.UserRole,task["id"])
                self.kanban.setItem(r,c,item)

    def selected_task_id(self):
        item=self.kanban.currentItem()
        return item.data(Qt.UserRole) if item else None
    def move_task(self):
        tid=self.selected_task_id()
        if tid: storage.update_task(tid,self.move_status.currentText()); self.refresh_pipeline(); self.refresh_dashboard()
    def delete_selected_task(self):
        tid=self.selected_task_id()
        if tid: storage.delete_task(tid); self.refresh_pipeline(); self.refresh_dashboard()

    def workflow_page(self):
        w,l=self.panel("Workflow Builder","Tạo chuỗi điều phối API cơ bản. Các bước Web yêu cầu người dùng thao tác thủ công.")
        self.workflow_name=QLineEdit("Quy trình Muse → Gemini")
        l.addWidget(QLabel("Tên workflow")); l.addWidget(self.workflow_name)
        self.workflow_steps=QPlainTextEdit()
        self.workflow_steps.setPlainText(json.dumps([
            {"step":1,"provider":"Muse","action":"draft"},
            {"step":2,"provider":"Gemini","action":"review"}
        ],ensure_ascii=False,indent=2))
        l.addWidget(QLabel("Định nghĩa workflow (JSON)")); l.addWidget(self.workflow_steps,1)
        row=QHBoxLayout()
        save=QPushButton("Lưu workflow"); save.clicked.connect(self.save_workflow)
        show=QPushButton("Xem workflow đã lưu"); show.clicked.connect(self.show_workflows)
        row.addWidget(save); row.addWidget(show); l.addLayout(row)
        self.workflow_saved=QTextEdit(); self.workflow_saved.setReadOnly(True); self.workflow_saved.setMaximumHeight(130); l.addWidget(self.workflow_saved)
        return w

    def save_workflow(self):
        try: steps=json.loads(self.workflow_steps.toPlainText())
        except Exception as e: QMessageBox.warning(self,"JSON không hợp lệ",str(e)); return
        if not isinstance(steps,list): QMessageBox.warning(self,"Sai định dạng","Workflow phải là một danh sách JSON."); return
        storage.save_workflow(self.workflow_name.text().strip() or "Workflow",steps)
        QMessageBox.information(self,"Đã lưu","Workflow đã được lưu vào SQLite.")
    def show_workflows(self):
        self.workflow_saved.setPlainText("\\n\\n".join(x["name"]+"\\n"+x["definition"] for x in storage.list_workflows()) or "Chưa có workflow.")

    def settings_page(self):
        w,l=self.panel("Cài đặt","Thiết lập giao diện và thông tin lưu trữ.")
        self.theme_select=QComboBox(); self.theme_select.addItems(["Tối","Sáng"])
        self.theme_select.currentIndexChanged.connect(lambda i:self.set_theme(i==0))
        l.addWidget(QLabel("Giao diện")); l.addWidget(self.theme_select)
        from .storage import APP_DIR, DB_PATH, PROFILE_DIR
        info=QLabel(f"Dữ liệu: {DB_PATH}\\nHồ sơ trình duyệt: {PROFILE_DIR}\\nGiới hạn tài khoản: 20")
        info.setWordWrap(True); l.addWidget(info); l.addStretch()
        return w

    def set_theme(self,dark):
        self.dark=dark; self.apply_theme()
    def toggle_theme(self):
        self.dark=not self.dark; self.apply_theme()
        if hasattr(self,"theme_select"): self.theme_select.blockSignals(True); self.theme_select.setCurrentIndex(0 if self.dark else 1); self.theme_select.blockSignals(False)
    def apply_theme(self): self.setStyleSheet(DARK if self.dark else LIGHT)

    def change_page(self,index):
        self.pages.setCurrentIndex(index); self.page_title.setText(self.nav.item(index).text())

    def refresh_dashboard(self):
        if not hasattr(self,"stat_accounts"): return
        tasks=storage.list_tasks()
        self.stat_accounts.value_label.setText(f"{len(self.accounts())} / 20")
        self.stat_tasks.value_label.setText(str(len(tasks)))
        self.stat_done.value_label.setText(str(sum(1 for t in tasks if t["status"]=="Hoàn thành")))

    def refresh_all(self):
        self.refresh_accounts(); self.refresh_pipeline(); self.refresh_dashboard()
        if hasattr(self,"chat_account"):
            self.chat_account.clear(); self.orch_first.clear(); self.orch_second.clear()
            for a in self.accounts():
                label=f"{a['name']} ({a['provider']})"
                self.chat_account.addItem(label,a["id"])
                if a["mode"]=="API":
                    self.orch_first.addItem(label,a["id"]); self.orch_second.addItem(label,a["id"])

    def closeEvent(self,event):
        self.browser.close_all()
        event.accept()
