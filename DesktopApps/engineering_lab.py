"""EngineeringLab native desktop workbench. Run from the existing .venv."""
import sys, os, csv, math
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt, QTimer, QProcess, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QPalette
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QDoubleSpinBox,QStackedWidget,QTextEdit,QListWidget,QSplitter,QFileDialog,QMessageBox,QScrollArea,QFrame)
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Outputs'; OUT.mkdir(exist_ok=True)
SCRIPTS={
'Circuits': [('RC schematic','circuit_test.py'),('RLC schematic','rlc_circuit.py'),('Inverting amplifier schematic','inverting_opamp.py'),('Amplifier waveform','opamp_simulation.py'),('RC analytical simulation','rc_simulation.py'),('Symbolic impedance','symbolic_test.py'),('SPICE DC analysis','spice_dc_analysis.py'),('SPICE transient analysis','spice_rc_transient.py'),('XSPICE gain test','xspice_gain.py')],
'ControlSystems':[('Original Bode plot','bodeplot.py')],
'ImageProcessing':[('Image scanner','image_scanner.py')],
'DocumentScanning':[('Tesseract reconstruction','reconstruct_notes.py'),('PaddleOCR (experimental)','math_scanner.py'),('Ollama (experimental, slow)','ai_math_scanner.py')],
'DesktopApps':[('Original RC desktop analyzer','rc_analyzer.py')],
'Examples':[('Library import check','test.py'),('Ngspice diagnostics','ngspice_diagnostics.py')]}

def label(text, size=12):
    w=QLabel(text); w.setWordWrap(True); w.setStyleSheet(f'font-size:{size}px;'); return w

def button(text, fn):
    w=QPushButton(text); w.clicked.connect(fn); return w

class Analyzer(QWidget):
    def __init__(self, kind, parent=None):
        super().__init__(parent); self.kind=kind; self.dark=True; self.data=None
        outer=QVBoxLayout(self); outer.addWidget(label({'RC':'RC charging analyzer','Bode':'Second-order frequency response','Signals':'Sinusoidal signal laboratory'}[kind],22))
        outer.addWidget(label('Analytical model • local computation • automatic exports',12))
        split=QSplitter(); outer.addWidget(split,1)
        left=QWidget(); formbox=QVBoxLayout(left); form=QFormLayout(); formbox.addLayout(form); self.inputs={}
        specs={'RC':[('Voltage (V)',5,.1,100,1),('Resistance (Ω)',1000,1,1e6,100),('Capacitance (μF)',100,.01,10000,10)],'Bode':[('Natural frequency (rad/s)',10,.1,10000,1),('Damping ratio',.5,.01,5,.05)],'Signals':[('Amplitude A (V)',5,0,100,.5),('Frequency A (Hz)',5,.1,1000,1),('Amplitude B (V)',2,0,100,.5),('Frequency B (Hz)',10,.1,1000,1),('Phase B (degrees)',0,-360,360,15)]}[kind]
        self.defaults={}
        for name,default,lo,hi,step in specs:
            w=QDoubleSpinBox(); w.setDecimals(3); w.setRange(lo,hi); w.setValue(default); w.setSingleStep(step); form.addRow(name,w); self.inputs[name]=w; self.defaults[name]=default
        self.result=label('',14); formbox.addWidget(self.result)
        self.formula=label(''); self.formula.hide(); formbox.addWidget(button('Calculations',lambda:self.formula.setVisible(self.formula.isHidden()))); formbox.addWidget(self.formula)
        formbox.addWidget(button('Reset',self.reset)); formbox.addWidget(button('Export now',self.export_now)); self.status=label(''); formbox.addWidget(self.status); formbox.addStretch(); split.addWidget(left)
        right=QWidget(); lay=QVBoxLayout(right); self.fig=Figure(figsize=(8,6),dpi=100); self.canvas=FigureCanvasQTAgg(self.fig); lay.addWidget(NavigationToolbar2QT(self.canvas,self)); lay.addWidget(self.canvas,1); split.addWidget(right); split.setSizes([280,780]); left.setMinimumWidth(220)
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(180); self.timer.timeout.connect(self.update_plot)
        self.save_timer=QTimer(self); self.save_timer.setSingleShot(True); self.save_timer.setInterval(1200); self.save_timer.timeout.connect(self.save)
        for w in self.inputs.values(): w.valueChanged.connect(lambda *_:self.timer.start())
        self.update_plot()
    def reset(self):
        for k,w in self.inputs.items(): w.setValue(self.defaults[k])
        self.update_plot()
    def update_plot(self):
        self.timer.stop(); vals=[w.value() for w in self.inputs.values()]; self.fig.clear(); bg='#111827' if self.dark else '#ffffff'; fg='#e5e7eb' if self.dark else '#182235'; blue='#38bdf8' if self.dark else '#1767c4'; red='#fb7185' if self.dark else '#d32f43'; self.fig.set_facecolor(bg)
        if self.kind=='RC':
            v,r,c=vals; tau=r*c*1e-6; t=np.linspace(0,5*tau,600); vc=v*(-np.expm1(-t/tau)); ic=v/r*np.exp(-t/tau)*1000
            ax0,a,b=self.fig.subplots(3,1,gridspec_kw={'height_ratios':[1,1.25,1.25]}); self.draw_rc(ax0,v,r,c,fg); a.plot(t,vc,color=blue,lw=1.3); b.plot(t,ic,color=red,lw=1.3); a.set_ylabel('Voltage (V)'); b.set_ylabel('Current (mA)'); b.set_xlabel('Time (s)'); a.set_xlim(0,5*tau); b.set_xlim(0,5*tau); self.result.setText(f'τ = {tau:.5g} s\nInitial current = {v/r*1000:.5g} mA\nFinal voltage = {v:g} V'); self.formula.setText('τ = RC\nVc(t) = Vs(1 − exp(−t/τ))\nIc(t) = (Vs/R) exp(−t/τ)'); self.data=(["Time (s)","Voltage (V)","Current (mA)"],zip(t,vc,ic)); self.arrays=(t,vc,ic); axes=[a,b]
        elif self.kind=='Bode':
            wn,z=vals; w=np.logspace(np.log10(wn)-2,np.log10(wn)+2,700); h=1/(1-(w/wn)**2+2j*z*w/wn); mag=20*np.log10(abs(h)); phase=np.angle(h,deg=True); a,b=self.fig.subplots(2,1,sharex=True); a.semilogx(w,mag,color=blue,lw=1.3); b.semilogx(w,phase,color=red,lw=1.3); a.set_ylabel('Magnitude (dB)'); b.set_ylabel('Phase (°)'); b.set_xlabel('Frequency (rad/s)'); self.result.setText(f'ωn = {wn:g} rad/s\nζ = {z:g}\nDC gain = 1'); self.formula.setText('H(s) = ωn² / (s² + 2ζωn s + ωn²)'); self.data=(["Frequency (rad/s)","Magnitude (dB)","Phase (deg)"],None); self.arrays=(w,mag,phase); axes=[a,b]
        else:
            A,f,B,g,p=vals; t=np.linspace(0,3/min(f,g),min(30000,max(1200,int(150*max(f,g)/min(f,g))))); x=A*np.sin(2*np.pi*f*t); y=B*np.sin(2*np.pi*g*t+np.deg2rad(p)); a=self.fig.add_subplot(); a.plot(t,x,'--',color=blue,lw=1,label='Signal A'); a.plot(t,y,'--',color=red,lw=1,label='Signal B'); a.plot(t,x+y,color='#22c55e' if self.dark else '#15803d',lw=1.3,label='Sum'); a.set_xlabel('Time (s)'); a.set_ylabel('Voltage (V)'); a.legend(facecolor=bg,labelcolor=fg); self.result.setText(f'TA = {1/f:.5g} s\nTB = {1/g:.5g} s'); self.formula.setText('x(t) = A sin(2πft)\ny(t) = B sin(2πgt + φ)\nz(t) = x(t) + y(t)'); self.data=(["Time (s)","A (V)","B (V)","Sum (V)"],None); self.arrays=(t,x,y,x+y); axes=[a]
        for ax in axes:
            ax.set_facecolor(bg); ax.tick_params(colors=fg,labelsize=9); ax.xaxis.label.set_color(fg); ax.yaxis.label.set_color(fg); ax.grid(True,alpha=.2,lw=.5); [s.set_color(fg) for s in ax.spines.values()]
        self.fig.subplots_adjust(left=.14,right=.96,bottom=.13,top=.96,hspace=.5); self.canvas.draw_idle(); self.save_timer.start()
    def draw_rc(self,ax,v,r,c,fg):
        from matplotlib.patches import Circle
        ax.set_facecolor(self.fig.get_facecolor()); ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-1,7); ax.set_ylim(-1,4)
        def line(x,y): ax.plot(x,y,color=fg,lw=1.3)
        line([0,0,1],[2.1,3,3]); line([1,1.2,1.45,1.7,1.95,2.2,2.45,2.7,3,6,6],[3,3,3.23,2.77,3.23,2.77,3.23,2.77,3,3,1.65]); line([5.65,6.35],[1.65,1.65]); line([5.65,6.35],[1.45,1.45]); line([6,6,0,0],[1.45,0,0,.9]); ax.add_patch(Circle((0,1.5),.6,fill=False,edgecolor=fg,lw=1.3)); ax.text(0,1.75,'+',ha='center',va='center',color=fg); ax.text(0,1.25,'−',ha='center',va='center',color=fg); ax.text(.8,1.5,f'{v:g} V',color=fg); ax.text(2,3.5,f'{r:g} Ω',ha='center',color=fg); ax.text(5.45,1.55,f'{c:g} μF',ha='right',color=fg); ax.plot(6,3,'o',color=fg,ms=4); ax.text(6,3.4,'Vout',ha='center',color=fg); line([0,0],[0,-.35]); line([-.35,.35],[-.35,-.35]); line([-.22,.22],[-.5,-.5]); line([-.1,.1],[-.65,-.65])
    def set_theme(self,dark): self.dark=dark; self.update_plot()
    def export_now(self): self.update_plot(); self.save_timer.stop(); self.save()
    def save(self):
        self.save_timer.stop(); folder=OUT/({'RC':'Circuits','Bode':'ControlSystems','Signals':'Signals'}[self.kind]); folder.mkdir(exist_ok=True); base={'RC':'UI_RC','Bode':'UI_Bode','Signals':'UI_Signals'}[self.kind]
        try:
            for ext in ('png','svg','pdf'): self.fig.savefig(folder/f'{base}.{ext}',dpi=180,facecolor=self.fig.get_facecolor())
            with (folder/f'{base}.csv').open('w',newline='',encoding='utf-8') as f: writer=csv.writer(f); writer.writerow(self.data[0]); writer.writerows(zip(*self.arrays))
            self.status.setText(f'Saved to Outputs/{folder.name}')
        except Exception as e: self.status.setText(f'Export failed: {e}')

class Workbench(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('EngineeringLab | Desktop Workbench'); self.resize(1200,760); self.setMinimumSize(760,500); self.dark=True; self.proc=QProcess(self); self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels); self.proc.readyReadStandardOutput.connect(self.read_log); self.proc.finished.connect(self.finished); self.proc.errorOccurred.connect(lambda e:self.log.append(f'Process error: {self.proc.errorString()}'))
        main=QWidget(); self.setCentralWidget(main); base=QVBoxLayout(main); top=QHBoxLayout(); top.addWidget(button('☰',self.toggle_nav)); top.addWidget(label('EngineeringLab',23)); top.addStretch(); self.theme=QComboBox(); self.theme.addItems(['Dark','Light','System']); self.theme.currentTextChanged.connect(self.apply_theme); top.addWidget(self.theme); base.addLayout(top)
        row=QHBoxLayout(); base.addLayout(row,1); self.nav=QListWidget(); self.nav.setFixedWidth(180); row.addWidget(self.nav); self.stack=QStackedWidget(); row.addWidget(self.stack,1); self.analyzers=[]
        self.home=QWidget(); h=QVBoxLayout(self.home); h.addWidget(label('Engineering workbench',28)); h.addWidget(label('Local computation. Native interface. One organized workspace.',14));
        for title,desc,idx in [('RC circuit analyzer','Voltage, current and circuit drawing',1),('Frequency response','Second-order Bode magnitude and phase',2),('Signal laboratory','Two signals and their superposition',3),('Existing tools','Run original SPICE, scanner and symbolic scripts',4),('Output library','Browse generated reports and figures',5)]:
            h.addWidget(button(title+'  —  '+desc,lambda checked=False,i=idx:self.nav.setCurrentRow(i)))
        h.addStretch(); self.add('Overview',self.home)
        for kind,name in [('RC','RC analyzer'),('Bode','Bode analyzer'),('Signals','Signals')]:
            a=Analyzer(kind); self.analyzers.append(a); self.add(name,a)
        tools=QWidget(); tl=QVBoxLayout(tools); tl.addWidget(label('Existing project tools',22)); tl.addWidget(label('Legacy tools run in separate processes; their original windows may open. AI tools are optional and may be slow.')); self.category=QComboBox(); self.category.addItems(SCRIPTS); self.category.currentTextChanged.connect(self.populate); tl.addWidget(self.category); self.tool=QComboBox(); tl.addWidget(self.tool); self.populate(self.category.currentText()); buttons=QHBoxLayout(); buttons.addWidget(button('Run selected tool',self.run)); buttons.addWidget(button('Stop',self.stop)); tl.addLayout(buttons); self.log=QTextEdit(); self.log.setReadOnly(True); tl.addWidget(self.log,1); self.add('Project tools',tools)
        files=QWidget(); fl=QVBoxLayout(files); fl.addWidget(label('Output library',22)); self.files=QListWidget(); fl.addWidget(self.files,1); self.files.itemDoubleClicked.connect(lambda item:QDesktopServices.openUrl(QUrl.fromLocalFile(str(OUT/item.text())))); fl.addWidget(button('Refresh',self.refresh)); fl.addWidget(button('Open Outputs folder',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(OUT))))); self.add('Outputs',files)
        self.nav.currentRowChanged.connect(self.navigate); self.nav.setCurrentRow(0); self.apply_theme('Dark')
    def add(self,name,page): self.nav.addItem(name); self.stack.addWidget(page)
    def navigate(self,i):
        if i>=0: self.stack.setCurrentIndex(i)
        if i==5: self.refresh()
    def toggle_nav(self): self.nav.setVisible(self.nav.isHidden())
    def refresh(self):
        self.files.clear()

        allowed = {'.png', '.jpg', '.jpeg', '.svg',
                   '.pdf', '.docx', '.md'}

        excluded_folders = {
            'build', 'dist', '_internal',
            '__pycache__', '.venv', '.git'
        }

        excluded_names = (
            '_grayscale', '_noise_reduction',
            '_binary', '_edges', '_contours',
            '_ocr', 'diagnostics', '_data'
        )

        priority = {
            '.pdf': 0,
            '.png': 1,
            '.svg': 2,
            '.docx': 3,
            '.md': 4,
            '.jpg': 5,
            '.jpeg': 6
        }

        results = {}

        for file in OUT.rglob('*'):
            if not file.is_file():
                continue

            relative = file.relative_to(OUT)
            extension = file.suffix.lower()

            if extension not in allowed:
                continue

            if any(part.lower() in excluded_folders
                   or part.startswith('.')
                   for part in relative.parts):
                continue

            if any(word in file.stem.lower()
                   for word in excluded_names):
                continue

            key = (relative.parent, file.stem)

            if key not in results:
                results[key] = relative
            elif priority[extension] < priority[
                    results[key].suffix.lower()]:
                results[key] = relative

        self.files.addItems(
            sorted(str(file) for file in results.values())
        )

    def populate(self,category): self.tool.clear(); [self.tool.addItem(name,filename) for name,filename in SCRIPTS[category]]
    def run(self):
        if self.proc.state()!=QProcess.ProcessState.NotRunning: self.log.append('A tool is already running. Stop it first.'); return
        cat=self.category.currentText(); script=ROOT/cat/self.tool.currentData(); exe=Path(sys.executable)
        if script.name=='math_scanner.py':
            for env in ('.venv-paddleocr','.venv_ai'):
                candidate=ROOT/env/'Scripts'/'python.exe'
                if candidate.exists(): exe=candidate; break
        if not script.exists(): self.log.append(f'Missing script: {script}'); return
        if script.name in ('ai_math_scanner.py','math_scanner.py') and QMessageBox.question(self,'Experimental OCR','This tool may be slow or inaccurate on this PC. Continue?')!=QMessageBox.StandardButton.Yes: return
        folder=OUT/cat; folder.mkdir(exist_ok=True); self.proc.setWorkingDirectory(str(folder)); self.log.append(f'Running {script.name} with {exe}'); self.proc.start(str(exe),['-u',str(script)])
    def read_log(self): self.log.moveCursor(self.log.textCursor().MoveOperation.End); self.log.insertPlainText(bytes(self.proc.readAllStandardOutput()).decode('utf-8',errors='replace'))
    def finished(self,code,status): self.read_log(); self.log.append(f'\nProcess exited: {code}'); self.refresh()
    def stop(self):
        if self.proc.state()!=QProcess.ProcessState.NotRunning: self.proc.kill()
    def apply_theme(self,mode):
        self.dark=mode=='Dark' or (mode=='System' and QApplication.palette().color(QPalette.ColorRole.Window).lightness()<128); bg='#111827' if self.dark else '#f7f9fc'; panel='#1e293b' if self.dark else '#ffffff'; fg='#e5e7eb' if self.dark else '#172033'; border='#334155' if self.dark else '#d5dce5'; self.setStyleSheet(f'QWidget{{background:{bg};color:{fg};font-family:Arial;font-size:12px;}} QPushButton,QComboBox,QDoubleSpinBox,QListWidget,QTextEdit{{background:{panel};border:1px solid {border};border-radius:5px;padding:6px;}} QPushButton:hover{{border-color:#38bdf8;}} QListWidget::item{{padding:10px;}} QListWidget::item:selected{{background:#17679a;color:white;}} QSplitter::handle{{background:{border};}}'); [a.set_theme(self.dark) for a in self.analyzers]
    def closeEvent(self,event):
        if self.proc.state()!=QProcess.ProcessState.NotRunning: self.proc.kill(); self.proc.waitForFinished(1000)
        for a in self.analyzers:
            if a.timer.isActive(): a.update_plot()
            if a.save_timer.isActive(): a.save()
        super().closeEvent(event)


import shutil


from PySide6.QtWidgets import (
    QGridLayout, QLineEdit, QListWidgetItem,
    QTextBrowser, QSizePolicy
)
from PySide6.QtGui import QPixmap
from PySide6.QtSvgWidgets import QSvgWidget


class StudioWorkbench(Workbench):

    def __init__(self):
        self.studio_ready = False
        super().__init__()

        self.setWindowTitle("EngineeringLab Studio")
        self.resize(1300, 800)
        self.nav.setFixedWidth(195)
        self.nav.setObjectName("StudioNav")

        self.build_home()
        self.build_results()

        self.studio_ready = True

        self.nav.setCurrentRow(0)
        self.stack.setCurrentIndex(0)

        self.apply_theme(self.theme.currentText())
        self.refresh()


    def replace_page(self, index, page):
        old = self.stack.widget(index)
        self.stack.removeWidget(old)
        self.stack.insertWidget(index, page)
        old.deleteLater()


    def build_home(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(18)

        layout.addWidget(label("Workspace / Overview", 12))

        hero = QFrame()
        hero.setObjectName("Hero")
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(24, 22, 24, 22)

        hl.addWidget(label("ENGINEERINGLAB STUDIO", 12))
        hl.addWidget(label("From theory to innovation.", 30))
        hl.addWidget(label(
            "Design, calculate, simulate and visualize.",
            15
        ))

        launch = button(
            "Open circuit laboratory",
            lambda: self.nav.setCurrentRow(1)
        )
        launch.setObjectName("Primary")
        launch.setMaximumWidth(210)
        hl.addWidget(launch)

        layout.addWidget(hero)
        layout.addWidget(label("Engineering tools", 22))

        grid = QGridLayout()
        grid.setSpacing(14)

        modules = [
            ("01", "Circuit laboratory",
             "Circuit schematics, voltage and current", 1, None),

            ("02", "Control systems",
             "Bode magnitude and phase response", 2, None),

            ("03", "Signal laboratory",
             "Waveforms and signal superposition", 3, None),

            ("04", "Symbolic mathematics",
             "Impedance and analytical calculations", 4, "Circuits"),

            ("05", "Computer vision",
             "Image enhancement and scanning", 4, "ImageProcessing"),

            ("06", "Document studio",
             "OCR and document reconstruction", 4, "DocumentScanning")
        ]

        for i, (number, title, desc, index, category) in enumerate(modules):

            card = QFrame()
            card.setObjectName("ToolCard")
            card.setMinimumHeight(140)

            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 14, 16, 14)

            number_label = label(number, 14)
            number_label.setObjectName("Accent")
            cl.addWidget(number_label)

            cl.addWidget(label(title, 18))
            cl.addWidget(label(desc, 12))
            cl.addStretch()

            action = button(
                "Open module",
                lambda checked=False, j=index, c=category:
                    self.open_module(j, c)
            )

            cl.addWidget(action)
            grid.addWidget(card, i // 3, i % 3)

        layout.addLayout(grid)

        recent = QHBoxLayout()
        recent.addWidget(label("Saved results", 20))
        recent.addStretch()
        recent.addWidget(button(
            "Open results library",
            lambda: self.nav.setCurrentRow(5)
        ))

        layout.addLayout(recent)
        layout.addWidget(label(
            "Browse, preview and export your engineering results.",
            13
        ))

        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)

        self.replace_page(0, scroll)


    def open_module(self, index, category=None):
        self.nav.setCurrentRow(index)

        if category:
            self.category.setCurrentText(category)

        if category == "Circuits":
            self.tool.setCurrentText("Symbolic impedance")


    def build_results(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 16, 20, 16)

        layout.addWidget(label("Results library", 26))
        layout.addWidget(label(
            "Preview and manage your finished engineering results.",
            13
        ))

        filters = QHBoxLayout()

        self.result_search = QLineEdit()
        self.result_search.setPlaceholderText("Search results...")
        filters.addWidget(self.result_search, 1)

        self.result_subject = QComboBox()
        self.result_subject.addItems(
            ["All subjects", "Circuits", "ControlSystems",
             "Signals", "Transforms", "ImageProcessing",
             "DocumentScanning", "DesktopApps", "Examples"]
        )
        filters.addWidget(self.result_subject)
        filters.addWidget(button("Refresh", self.refresh))

        layout.addLayout(filters)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.result_list = QListWidget()
        self.result_list.setMinimumWidth(220)
        splitter.addWidget(self.result_list)

        viewer = QWidget()
        vl = QVBoxLayout(viewer)

        self.preview_title = label("Select a result", 20)
        vl.addWidget(self.preview_title)

        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidgetResizable(True)

        self.preview_image = QLabel()
        self.preview_image.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.preview_scroll.setWidget(self.preview_image)

        self.preview_stack = QStackedWidget()
        self.preview_stack.addWidget(self.preview_scroll)

        self.preview_text = QTextBrowser()
        self.preview_stack.addWidget(self.preview_text)

        self.preview_svg = QSvgWidget()
        self.preview_stack.addWidget(self.preview_svg)

        vl.addWidget(self.preview_stack, 1)

        self.preview_pixmap = None

        actions = QHBoxLayout()

        self.result_format = QComboBox()
        actions.addWidget(self.result_format)
        actions.addStretch()

        actions.addWidget(button(
            "Copy image", self.copy_result
        ))
        actions.addWidget(button(
            "Save as", self.save_result
        ))
        actions.addWidget(button(
            "Open file", self.open_result_file
        ))

        vl.addLayout(actions)

        self.result_status = label("")
        vl.addWidget(self.result_status)

        splitter.addWidget(viewer)
        splitter.setSizes([300, 800])

        layout.addWidget(splitter, 1)

        self.result_search.textChanged.connect(self.refresh)
        self.result_subject.currentTextChanged.connect(self.refresh)

        self.result_list.currentItemChanged.connect(
            self.select_result
        )

        self.result_format.currentIndexChanged.connect(
            self.show_result
        )

        self.replace_page(5, page)


    def refresh(self, *args):

        if not getattr(self, "studio_ready", False):
            return

        allowed = {
            ".png", ".jpg", ".jpeg",
            ".svg", ".pdf", ".docx", ".md", ".txt"
        }

        excluded = {
            "build", "dist", "_internal",
            "__pycache__", "tools"
        }

        unwanted = (
            "_grayscale", "_noise_reduction",
            "_binary", "_edges", "_contours",
            "_ocr", "diagnostics", "_data"
        )

        groups = {}

        for path in OUT.rglob("*"):

            if not path.is_file():
                continue

            relative = path.relative_to(OUT)

            if any(
                part.lower() in excluded or part.startswith(".")
                for part in relative.parts
            ):
                continue

            if path.suffix.lower() not in allowed:
                continue

            if any(x in path.stem.lower() for x in unwanted):
                continue

            subject = relative.parts[0]

            selected = self.result_subject.currentText()

            if selected != "All subjects" and subject != selected:
                continue

            name = path.stem.replace("_", " ")

            query = self.result_search.text().lower()

            if query and query not in str(relative).lower():
                continue

            groups.setdefault(
                (relative.parent, name),
                []
            ).append(path)

        self.result_list.clear()

        priority = {
            ".png": 0, ".jpg": 1, ".jpeg": 2,
            ".svg": 3, ".md": 4, ".pdf": 5
        }

        for (parent, name), paths in sorted(
            groups.items(), key=lambda x: str(x[0])
        ):

            paths.sort(key=lambda p:
                priority.get(p.suffix.lower(), 6)
            )

            item = QListWidgetItem(
                name.removeprefix("UI ") + "\n" + str(parent)
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                [str(p) for p in paths]
            )

            self.result_list.addItem(item)

        self.result_status.setText(
            f"{len(groups)} finished results"
        )

        if self.result_list.count():
            self.result_list.setCurrentRow(0)
        else:
            self.select_result(None)


    def select_result(self, item, previous=None):

        self.result_format.blockSignals(True)
        self.result_format.clear()

        if item:
            for filename in item.data(Qt.ItemDataRole.UserRole):
                path = Path(filename)

                self.result_format.addItem(
                    path.suffix.upper().lstrip("."),
                    filename
                )

            self.preview_title.setText(
                item.text().splitlines()[0]
            )

        self.result_format.blockSignals(False)
        self.show_result()


    def show_result(self, *args):

        filename = self.result_format.currentData()
        self.preview_pixmap = None

        if not filename:
            self.preview_stack.setCurrentIndex(1)
            self.preview_text.setPlainText("No result selected.")
            return

        path = Path(filename)
        ext = path.suffix.lower()

        if ext in (".png", ".jpg", ".jpeg"):

            self.preview_pixmap = QPixmap(str(path))
            self.preview_stack.setCurrentIndex(0)
            self.fit_image()

        elif ext == ".svg":

            self.preview_svg.load(str(path))
            self.preview_stack.setCurrentIndex(2)

        elif ext in (".md", ".txt"):

            text = path.read_text(
                encoding="utf-8", errors="replace"
            )

            self.preview_stack.setCurrentIndex(1)

            if ext == ".md":
                self.preview_text.setMarkdown(text)
            else:
                self.preview_text.setPlainText(text)

        elif ext == ".pdf":

            try:
                import fitz

                with fitz.open(str(path)) as doc:
                    pm = doc[0].get_pixmap()
                    pixmap = QPixmap()
                    pixmap.loadFromData(pm.tobytes("png"))

                self.preview_pixmap = pixmap
                self.preview_stack.setCurrentIndex(0)
                self.fit_image()

            except Exception:
                self.preview_stack.setCurrentIndex(1)
                self.preview_text.setPlainText(
                    "PDF preview unavailable. Use Open file."
                )

        else:

            self.preview_stack.setCurrentIndex(1)
            self.preview_text.setPlainText(
                "Use Open file to view this document."
            )


    def fit_image(self):

        if self.preview_pixmap is None:
            return

        size = self.preview_scroll.viewport().size()

        self.preview_image.setPixmap(
            self.preview_pixmap.scaled(
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )


    def resizeEvent(self, event):

        super().resizeEvent(event)

        if getattr(self, "studio_ready", False):
            self.fit_image()


    def copy_result(self):

        if self.preview_pixmap is not None:

            QApplication.clipboard().setPixmap(
                self.preview_pixmap
            )
            self.result_status.setText("Image copied.")

        else:
            self.result_status.setText(
                "Select a raster image or PDF preview first."
            )


    def save_result(self):

        filename = self.result_format.currentData()

        if not filename:
            return

        destination, _ = QFileDialog.getSaveFileName(
            self, "Save result", Path(filename).name
        )

        if destination:
            shutil.copy2(filename, destination)
            self.result_status.setText("Result saved.")


    def open_result_file(self):

        filename = self.result_format.currentData()

        if filename:

            opened = QDesktopServices.openUrl(
                QUrl.fromLocalFile(filename)
            )

            if not opened:
                QMessageBox.warning(
                    self, "Cannot open file",
                    "No compatible external application found."
                )


    def apply_theme(self, mode):

        super().apply_theme(mode)

        bg = "#0d1117" if self.dark else "#f4f7fb"
        panel = "#161b22" if self.dark else "#ffffff"
        fg = "#e6edf3" if self.dark else "#172033"
        border = "#30363d" if self.dark else "#dce3ed"
        hover = "#153448" if self.dark else "#e0f2fe"
        hero = "#12364c" if self.dark else "#dbeafe"

        self.setStyleSheet(f"""
            QWidget {{
                background: {bg};
                color: {fg};
                font-family: Arial;
                font-size: 13px;
            }}

            QFrame#Hero {{
                background: {hero};
                border: 1px solid #387ba4;
                border-radius: 12px;
            }}

            QFrame#ToolCard {{
                background: {panel};
                border: 1px solid {border};
                border-radius: 10px;
            }}

            QFrame#ToolCard:hover {{
                border-color: #38bdf8;
            }}

            QFrame#ToolCard QLabel, QFrame#Hero QLabel {{
                background: transparent;
            }}

            QLabel#Accent {{
                color: #38bdf8;
                font-weight: bold;
            }}

            QPushButton, QComboBox, QDoubleSpinBox,
            QLineEdit {{
                background: {panel};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 7px 12px;
            }}

            QPushButton:hover {{
                background: {hover};
                border-color: #38bdf8;
            }}

            QPushButton#Primary {{
                background: #38bdf8;
                color: #081521;
                font-weight: bold;
            }}

            QListWidget, QTextEdit, QTextBrowser {{
                background: {panel};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 5px;
            }}

            QListWidget::item {{
                padding: 10px;
                margin: 3px;
                border-radius: 5px;
            }}

            QListWidget::item:selected {{
                background: {hover};
                color: {fg};
            }}

            QListWidget::item:hover {{
                background: {hover};
            }}

            QSplitter::handle {{
                background: {border};
                width: 3px;
            }}

            QScrollArea {{
                border: none;
            }}

            QScrollBar:vertical {{
                width: 8px;
                background: transparent;
            }}

            QScrollBar::handle:vertical {{
                background: {border};
                border-radius: 4px;
                min-height: 30px;
            }}
        """)




# FUNDAMENTALS_INTEGRATION
import sys
from pathlib import Path

_project_root = Path(__file__).resolve().parents[1]

if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from Fundamentals.workspace import FundamentalsWorkspace


class IntegratedWorkbench(StudioWorkbench):

    def __init__(self):
        super().__init__()

        self.fundamentals = FundamentalsWorkspace()

        self.add(
            "Basic Circuit Knowledge",
            self.fundamentals
        )




# DC_SOLVER_INTEGRATION

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton
)


class SimulationWorkbench(IntegratedWorkbench):

    def __init__(self):

        super().__init__()

        page = QWidget()
        layout = QVBoxLayout(page)

        launch = QPushButton("Open DC Circuit Laboratory")
        layout.addWidget(launch)

        def load_solver():

            from Circuits.dc_solver import DCSolver

            solver = DCSolver()

            layout.removeWidget(launch)
            launch.deleteLater()

            layout.addWidget(solver)

        launch.clicked.connect(load_solver)

        self.add("DC Circuit Solver", page)




# NATIVE_SIMULATOR_STAGE_01

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel
)


class NativeSimulatorWorkbench(SimulationWorkbench):

    def __init__(self):

        super().__init__()

        page = QWidget()
        layout = QVBoxLayout(page)

        self.native_simulator = None

        def load_simulator():

            if self.native_simulator is not None:
                return

            from Simulator.workspace import SimulatorWorkspace

            self.native_simulator = SimulatorWorkspace()
            layout.addWidget(self.native_simulator)

        self.add("Circuit Simulator", page)

        index = self.stack.indexOf(page)

        def activate_simulator(current):

            if current == index:
                load_simulator()

        self.stack.currentChanged.connect(
            activate_simulator
        )

        if self.stack.currentIndex() == index:
            load_simulator()


if __name__=='__main__':
    app=QApplication(sys.argv); app.setFont(QFont('Arial',10)); win=NativeSimulatorWorkbench(); win.show(); sys.exit(app.exec())
