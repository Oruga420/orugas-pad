import os,sys,json,time,subprocess,traceback,threading
from pathlib import Path
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtNetwork import QLocalServer,QLocalSocket
import pad,cam
BASE=Path(__file__).resolve().parent
HOME=Path(os.environ['LOCALAPPDATA'])/'OrugasPad'
HOME.mkdir(exist_ok=True)
CFG=HOME/'teclas.json'
DEFAULT=list(range(6))
names=['Escritorio →','Escritorio ←','Claude Code','Orugas Cam','Oruga Flow','Minimizar todo']
details=['Ir a la derecha','Ir a la izquierda','Nueva terminal','Encender cámara','Mantén para dictar','Todas las ventanas']
colors=['#b4f480','#b4f480','#ffb28c','#88d8ff','#ff8285','#c5aeff']
icons=['M3 12h17m-7-7 7 7-7 7','M21 12H4m7-7-7 7 7 7','M3 5l7 7-7 7m10 0h8','M4 5h9q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2M15 10l7-4v12l-7-4','M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0','M3 19h18M12 3v11m-6-6 6 6 6-6']
def glyph(d,color,size=28):
    img=QPixmap(size*2,size*2);img.fill(Qt.GlobalColor.transparent);img.setDevicePixelRatio(2)
    painter=QPainter(img)
    QSvgRenderer(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{d}" stroke="{color}" fill="none" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>'.encode()).render(painter,QRectF(0,0,size,size))
    painter.end()
    return img
def label(s,style=''):
    x=QLabel(s);x.setStyleSheet(style);return x
def button(s,fn):
    b=QPushButton(s);b.clicked.connect(fn);b.setCursor(Qt.CursorShape.PointingHandCursor);return b
def load():
    try:
        order=json.loads(CFG.read_text())
        if sorted(order)==DEFAULT and all(type(i)==int for i in order): return order
    except Exception: pass
    return DEFAULT[:]
class Cap(QFrame):
    def __init__(self,host,i):
        super().__init__();self.host=host;self.i=i;self.setAcceptDrops(True);self.setObjectName('cap')
        self.setFixedSize(155,128);self.setCursor(Qt.CursorShape.OpenHandCursor)
        lay=QVBoxLayout(self);lay.setContentsMargins(14,13,14,15);lay.setSpacing(1)
        row=QHBoxLayout();lay.addLayout(row)
        self.icon=QLabel();row.addWidget(self.icon);row.addStretch();row.addWidget(label('0'+str(i+1),'color:#afb5be;font:bold 12px Consolas'))
        lay.addStretch();self.title=label('','font:bold 15px "Segoe UI"');lay.addWidget(self.title)
        self.sub=label('','font:12px "Segoe UI";color:#b8bec9');lay.addWidget(self.sub)
        self.active=False
    def paint(self,active=False):
        self.active=active
        a=self.host.order[self.i];color=colors[a]
        self.icon.setPixmap(glyph(icons[a],color))
        self.title.setText(names[a]);self.sub.setText(details[a])
        self.setToolTip('Arrastra para intercambiar · Doble clic para probar' if a!=4 else 'Arrastra para intercambiar · Doble clic y mantén para dictar')
        self.setStyleSheet('QFrame#cap{background:#30353d;border:2px solid '+(color if active else '#414750')+'; border-bottom:5px solid '+(color if active else '#20232b')+';border-radius:15px}QFrame#cap:hover{background:#393f48;border-color:'+color+'}')
    def mousePressEvent(self,e): self.pos0=e.position().toPoint()
    def mouseDoubleClickEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton: self.host.fire(self.i,mouse=True)
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton:self.host.release(('mouse',self.i))
    def mouseMoveEvent(self,e):
        if self.host.flow.source==('mouse',self.i): return
        if e.buttons() & Qt.MouseButton.LeftButton and (e.position().toPoint()-self.pos0).manhattanLength()>9:
            drag=QDrag(self);m=QMimeData();m.setData('application/x-orugaspad',bytes([self.i]));drag.setMimeData(m)
            drag.setPixmap(self.grab());drag.setHotSpot(self.pos0);drag.exec(Qt.DropAction.MoveAction)
    def dragEnterEvent(self,e):
        if isinstance(e.source(),Cap) and e.source()!=self: e.acceptProposedAction();self.paint(True)
    def dragLeaveEvent(self,e): self.paint()
    def dropEvent(self,e):
        if isinstance(e.source(),Cap):
            self.host.swap(e.source().i,self.i);e.acceptProposedAction();self.paint()
class Dial(QWidget):
    def __init__(self):
        super().__init__();self.setFixedSize(112,216)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(56,64)
        for i in range(31):
            p.save();p.rotate(-135+i*9);p.setPen(QPen(QColor('#a8d990' if i<16 else '#525960'),2));p.drawLine(0,-53,0,-49);p.restore()
        g=QLinearGradient(-20,-42,20,42);g.setColorAt(0,QColor('#646a71'));g.setColorAt(1,QColor('#23262b'))
        p.setBrush(g);p.setPen(QPen(QColor('#101215'),3));p.drawEllipse(-44,-44,88,88)
        p.setPen(QPen(QColor('#767c82'),1));p.drawEllipse(-39,-39,78,78)
        p.setPen(QPen(QColor('#c1ff96'),3));p.drawLine(0,-37,0,-26)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#e8edf5'));p.drawPolygon(QPolygon([QPoint(-11,-7),QPoint(-11,7),QPoint(0,0)]));p.drawRect(4,-6,3,13);p.drawRect(10,-6,3,13)
        for y,s,col in [(54,'Volumen','#e3e7ed'),(73,'Play / pausa','#b9bfc9'),(108,'Fija','#b5ef91')]:
            p.setPen(QColor(col));p.drawText(QRect(-56,y,112,21),Qt.AlignmentFlag.AlignCenter,s)
        p.end()
class Window(QWidget):
    notice=pyqtSignal(str)
    def __init__(self):
        super().__init__();self.order=load();self.last=None;self.camproc=None;self.busy=False
        self.setWindowTitle('Orugas Pad');self.setFixedSize(700,498)
        self.setStyleSheet("""
        QWidget{color:#eff1f4;font:13px 'Segoe UI';background:transparent}
        QWidget#main{background:#191c21}
        QPushButton{border:1px solid #464d55;border-radius:8px;background:#272c33;padding:7px 12px;font-weight:600}
        QPushButton:hover{background:#3b4149} QPushButton:checked{background:#b4f480;color:#161e12}
        QPushButton:disabled{color:#82858b;background:#1c2026}
        QFrame#board{background:#101216;border-radius:22px;border:1px solid #383d44}
        """);self.setObjectName('main')
        outer=QVBoxLayout(self);outer.setContentsMargins(24,18,24,16);outer.setSpacing(12)
        header=QHBoxLayout();outer.addLayout(header)
        logo=QLabel();logo.setPixmap(app.windowIcon().pixmap(36,36));header.addWidget(logo);header.addSpacing(6)
        header.addWidget(label('Orugas Pad','font:bold 25px "Segoe UI"'));header.addStretch()
        self.usb=label('');header.addWidget(self.usb);header.addSpacing(12)
        self.test=button('Probar teclas',self.testing);self.test.setCheckable(True);header.addWidget(self.test)
        self.help=label('Arrastra una acción a otra tecla para intercambiarlas. Se guarda al instante.','color:#bbc1cb;font-size:14px');outer.addWidget(self.help)
        board=QFrame();board.setObjectName('board');outer.addWidget(board)
        layout=QHBoxLayout(board);layout.setContentsMargins(15,15,15,15);grid=QGridLayout();grid.setSpacing(10);grid.setAlignment(Qt.AlignmentFlag.AlignCenter);layout.addLayout(grid)
        self.caps=[Cap(self,i) for i in DEFAULT]
        for i,cap in enumerate(self.caps):grid.addWidget(cap,i//3,i%3);cap.paint()
        layout.addStretch();layout.addWidget(Dial())
        bar=QHBoxLayout();outer.addLayout(bar);self.msg=label('Listo  ·  Doble clic para ejecutar','color:#bac2ca');bar.addWidget(self.msg,1)
        self.undo=button('Deshacer',self.back);bar.addWidget(self.undo);self.undo.setEnabled(False)
        bar.addWidget(button('Restablecer',lambda:self.save(DEFAULT[:])))
        self.tray=QSystemTrayIcon(app.windowIcon(),self);self.tray.setToolTip('Orugas Pad')
        self.menu=QMenu();self.menu.addAction('Abrir Orugas Pad',self.open)
        self.init_record();self.menu.addSeparator();self.menu.addAction('Salir',app.quit);self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(lambda reason:self.open() if reason==QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show();self.notice.connect(self.feedback)
        self.timer=QTimer(self);self.timer.timeout.connect(self.update_usb);self.timer.start(2000);self.update_usb()
        self.raw=pad.Pad(self,self.fire,self.release);app.installNativeEventFilter(self.raw)
    def update_usb(self):
        ok=pad.online();self.usb.setText('●  Conectado' if ok else '○  Sin conexión');self.usb.setStyleSheet('font-weight:600;color:'+('#b4f480' if ok else '#ffd295'))
    def feedback(self,s):
        self.msg.setToolTip(s);self.msg.setText(self.msg.fontMetrics().elidedText(s,Qt.TextElideMode.ElideRight,395))
        if not self.isVisible() or self.isMinimized() or s.startswith('Error'): self.tray.showMessage('Orugas Pad',s)
    def open(self):
        self.showNormal();pad.u.ShowWindow(pad.w.HWND(int(self.winId())),9);self.raise_();self.activateWindow()
    def closeEvent(self,e):
        e.ignore();self.test.setChecked(False);self.testing();self.hide()
    def testing(self):
        self.test.setText('Terminar prueba' if self.test.isChecked() else 'Probar teclas')
        self.help.setText('Presiona una tecla física para identificarla. Las acciones están en pausa.' if self.test.isChecked() else 'Arrastra una acción a otra tecla para intercambiarlas. Se guarda al instante.')
        self.feedback('Esperando una tecla…' if self.test.isChecked() else 'Atajos activos')
    def swap(self,i,j):
        new=self.order[:];new[i],new[j]=new[j],new[i];self.save(new)
    def save(self,new):
        if new==self.order:return
        try:
            tmp=CFG.with_suffix('.tmp');tmp.write_text(json.dumps(new));tmp.replace(CFG)
        except OSError as e: self.feedback('Error al guardar · '+str(e));return
        self.last,self.order=self.order,new;self.undo.setEnabled(True)
        for cap in self.caps:cap.paint()
        self.feedback('✓  Distribución guardada')
    def back(self):
        if self.last is not None:self.save(self.last);self.last=None;self.undo.setEnabled(False)
    def fire(self,i,mouse=False):
        cap=self.caps[i];a=self.order[i];cap.paint(True);QTimer.singleShot(600,cap.paint)
        self.msg.setText(f'Tecla {i+1}  ·  {names[a]}')
        if self.test.isChecked():return
        try:
            if a<2:pad.chord(91,17,39 if a==0 else 37)
            elif a==2:
                exe=Path.home()/'.local/bin/claude.exe'
                if not exe.exists():raise FileNotFoundError(exe)
                subprocess.Popen(['wt.exe','-w','new','new-tab','-d',str(Path.home()),str(exe)],cwd=Path.home())
            elif a==3 and not self.busy:
                self.busy=True;threading.Thread(target=self.camera,daemon=True).start()
            elif a==4:
                self.flow.press(('mouse',i) if mouse else i)
                self.msg.setText('Oruga Flow · Suelta para transcribir')
            elif a==5:pad.chord(91,77)
        except Exception as e:self.feedback('Error · '+str(e))
    def camera(self):
        try:
            if cam.ensure():self.notice.emit('Orugas Cam ya está activa');return
            wake=HOME/'encender'
            if self.camproc and self.camproc.poll() is None:wake.touch()
            else:
                wake.unlink(missing_ok=True)
                with (HOME/'cam.log').open('a') as log:
                    self.camproc=subprocess.Popen([sys.executable,'-B',str(BASE/'cam.py')],stderr=log,creationflags=0x08000000)
            for _ in range(60):
                time.sleep(.4)
                if (cam.status() or {}).get('active'):self.notice.emit('Orugas Cam encendida');return
                if self.camproc.poll() is not None:break
            self.notice.emit('Error · Revisa la MX Brio y el permiso de cámara de Chrome.')
        except Exception as e:self.notice.emit('Error · '+str(e))
        finally:self.busy=False
    def init_record(self):
        self.flow=pad.Dictation()
        self.menu.addSeparator()
        self.menu.addAction('Abrir grabaciones anteriores',self.open_folder)
        app.aboutToQuit.connect(self.shutdown)
        self.check=QTimer(self)
        self.check.timeout.connect(self.check_release)
        self.check.start(250)
        self.missed=0
    def check_release(self):
        key=self.flow.source
        if key is None:
            self.missed=0
            return
        vk=124+key if isinstance(key,int) else 1
        self.missed=0 if pad.u.GetAsyncKeyState(vk)&0x8000 else self.missed+1
        if self.missed>=2:
            if isinstance(key,int):self.raw.down.discard(key)
            self.release(key)
    def release(self,key):
        if self.flow.release(key):
            self.missed=0
            self.msg.setText('Oruga Flow · Tecla liberada')
    def open_folder(self):
        folder=Path.home()/'Music'/'Orugas Record'
        if folder.exists():os.startfile(folder)
    def shutdown(self):
        self.flow.release()
        self.tray.hide()

if __name__=='__main__':
    app=QApplication(sys.argv);app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(BASE/'pad.ico')))
    key='OrugasPad-'+os.getenv('USERNAME','local')
    client=QLocalSocket();client.connectToServer(key)
    if client.waitForConnected(400):
        client.write(b'open');client.flush();client.waitForDisconnected(1000);sys.exit(0)
    server=QLocalServer();server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(key):sys.exit(1)
    def errors(*args):
        with (HOME/'errores.log').open('a') as file:traceback.print_exception(*args,file=file)
    sys.excepthook=errors
    win=Window()
    def focus():
        conn=server.nextPendingConnection();conn.close();win.open()
    server.newConnection.connect(focus)
    if '--tray' not in sys.argv:win.open()
    sys.exit(app.exec())



