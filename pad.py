import ctypes as c, ctypes.wintypes as w
from PyQt6.QtCore import QAbstractNativeEventFilter,QTimer
u=c.WinDLL('user32',use_last_error=True)
class Device(c.Structure):
    _fields_=[('page',w.WORD),('usage',w.WORD),('flags',w.DWORD),('target',w.HWND)]
class Header(c.Structure):
    _fields_=[('type',w.DWORD),('size',w.DWORD),('device',w.HANDLE),('param',w.WPARAM)]
class Input(c.Structure):
    _fields_=[('head',Header),('scan',w.WORD),('flags',w.WORD),('reserved',w.WORD),('key',w.WORD),('msg',w.UINT),('extra',w.ULONG)]
class Entry(c.Structure):
    _fields_=[('device',w.HANDLE),('type',w.DWORD)]
def is_pad(handle):
    n=w.UINT(512)
    name=c.create_unicode_buffer(512)
    if not handle or u.GetRawInputDeviceInfoW(w.HANDLE(handle),0x20000007,name,c.byref(n))<=0: return False
    return 'hid#vid_1189&pid_8890&mi_' in name.value.lower()
def online():
    n=w.UINT()
    u.GetRawInputDeviceList(None,c.byref(n),c.sizeof(Entry))
    items=(Entry*n.value)()
    if u.GetRawInputDeviceList(items,c.byref(n),c.sizeof(Entry))<0: return False
    return any(i.type==1 and is_pad(i.device) for i in items)
class Pad(QAbstractNativeEventFilter):
    def __init__(self,window,callback,release=None):
        super().__init__()
        self.callback=callback
        self.release=release
        self.down=set()
        self.dev=Device(1,6,0x2100,int(window.winId()))
        if not u.RegisterRawInputDevices(c.byref(self.dev),1,c.sizeof(Device)): raise c.WinError(c.get_last_error())
    def nativeEventFilter(self,t,p):
        m=w.MSG.from_address(int(p))
        if m.message==0xfe and m.wParam==2:
            for k in list(self.down):
                if self.release:QTimer.singleShot(0,lambda key=k:self.release(key))
            self.down.clear()
        if m.message==255:
            data=Input()
            n=w.UINT(c.sizeof(data))
            if u.GetRawInputData(w.HANDLE(m.lParam),0x10000003,c.byref(data),c.byref(n),c.sizeof(Header))==c.sizeof(data):
                if data.head.type==1 and 124<=data.key<130 and is_pad(data.head.device):
                    k=data.key-124
                    if data.flags&1:
                        if k in self.down and self.release:QTimer.singleShot(0,lambda:self.release(k))
                        self.down.discard(k)
                    elif k not in self.down:
                        self.down.add(k)
                        QTimer.singleShot(0,lambda:self.callback(k))
        return False,0
class Key(c.Structure):
    _fields_=[('type',w.DWORD),('vk',w.WORD),('scan',w.WORD),('flags',w.DWORD),('time',w.DWORD),('extra',c.c_size_t)]
class Event(c.Structure):
    _fields_=[('type',w.DWORD),('body',c.c_uint64*4)]
def chord(*keys):
    events=(Event*(2*len(keys)))()
    for i,key in enumerate((*keys,*reversed(keys))):
        events[i].type=1
        k=KeyBody.from_address(c.addressof(events[i].body))
        k.vk=key
        k.flags=(1 if key in (91,37,39) else 0)|(2 if i>=len(keys) else 0)
    if u.SendInput(len(events),events,c.sizeof(Event))!=len(events): raise RuntimeError('Windows bloqueó el atajo')
class KeyBody(c.Structure):
    _fields_=Key._fields_[1:]

# Señales locales de sesión. El audio y las credenciales quedan en Oruga Flow.
kernel=c.WinDLL('kernel32',use_last_error=True)
kernel.CreateEventW.argtypes=[c.c_void_p,w.BOOL,w.BOOL,w.LPCWSTR]
kernel.CreateEventW.restype=w.HANDLE
kernel.OpenEventW.argtypes=[w.DWORD,w.BOOL,w.LPCWSTR]
kernel.OpenEventW.restype=w.HANDLE
for op in (kernel.SetEvent,kernel.ResetEvent,kernel.CloseHandle):op.argtypes=[w.HANDLE]
class Dictation:
    def __init__(self):
        self.handle=None
        self.source=None
    def press(self,source):
        if self.handle:return
        target=kernel.OpenEventW(2,False,r'Local\OrugaFlow.PadPress')
        if not target:raise RuntimeError('Abre Oruga Flow para dictar.')
        try:
            self.handle=kernel.CreateEventW(None,True,True,r'Local\OrugaFlow.PadHeld')
            if not self.handle or not kernel.SetEvent(self.handle) or not kernel.SetEvent(target):
                self.release()
                raise RuntimeError('No se pudo iniciar el dictado.')
            self.source=source
        finally:kernel.CloseHandle(target)
    def release(self,source=None):
        if self.handle and (source is None or self.source==source):
            kernel.ResetEvent(self.handle)
            kernel.CloseHandle(self.handle)
            self.source=self.handle=None
            return True
        return False
